# -*- coding: utf-8 -*-
"""گام ۵۶۱ — رسیدگی به کاتالوگ D1 تا D8 هستهٔ Vehicle
Network Toolbox گام ۵۵۸.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
transmitPeriodic(canch,msg,'On',period) با دورهٔ پیش‌فرض
0.5 ثانیه و transmitPeriodic(canch,msg,'Off') و امکان
تغییر هنگام آنلاین‌بودن کانال و مثال دورهٔ 1 ثانیه؛
transmitEvent(canch,msg,'On'/'Off') که نوشتن Data یا
Signals پیام ثبت‌شده فرستادن خودکار را برمی‌انگیزد و
مثال EngineMsg با ID برابر 100 و Data برابر
[250 100 0 0 20 0 0 0] و سپس Signals.VehicleSpeed برابر
60؛ transmitConfiguration(canch) با بخش‌های Periodic
Messages و Event Messages و ستون‌های ID و Extended و
Name و Data؛ replay(canch,messages)؛ receive با
OutputFormat برابر 'timetable' و ستون‌های Time و ID و
Extended و Name و Data و Length و Signals و Error و
Remote و صورت CAN FD با ProtocolMode و DLC و BRS و ESI
(دوازده ستون)؛ ویژگی‌های کانال InitialTimestamp از
گونهٔ datetime و [0x0 datetime] پیش از start و
MessageReceivedFcn و MessageReceivedFcnCount با پیش‌فرض
1 و مثال شمار 200 و ReceiveErrorCount و
TransmitErrorCount و TransceiverName و Index؛ کلاس‌های
can.Message و can.Channel و can.Database و
j1939.Channel؛ j1939Channel(db,vendor,device,index) و
j1939ParameterGroup(db,name) و discard و filterBlockOnly
(chan,pgname) و ویژگی‌های ParameterGroupsAvailable و
ParameterGroupsReceived و ParameterGroupsTransmitted و
FilterPassList و FilterBlockList و قالب شناسهٔ 29 بیتی
Priority و Reserved و Data Page و PDU Format و PDU
Specific و Source Address و طول PG تا 1785 بایت؛
canMessageTimetable(msg[,database]) و
canFDMessageTimetable و canSignalTimetable(msgtimetable
[,msgnames]) که ساختاری با میدان هر پیام یکتا یا با نام
مشخص یک timetable برمی‌گرداند؛ canMessageImport و
canSignalImport با صورت‌های (file,'Vector'[,db],
'OutputFormat','timetable') و (file,'Kvaser',db)؛
blfread(blfFile[,chanID][,Name,Value]) با سلول timetable
برای همهٔ کانال‌ها و timetable برای کانال مشخص و
blfwrite(blfFile,data,chanID,prot) فقط برای فایل تازه و
blfinfo با میدان‌های Name و Objects و StartTime و
EndTime و ChannelList با ستون‌های ChannelID و Protocol
و Objects؛ arxmlDatabase(file.arxml) با ویژگی CAN و
جدول Frame با ستون‌های Name و Path و ID و Extended و
StartBit و Length و ByteOrder و PDU و FrameTriggering و
جدول PDU.ISignalIPDU و ISignal و تنها ISignalIPDU
پشتیبانی می‌شود؛ linDatabase و linMessageTimetable از
R2025a؛ startbit کم‌ارزش‌ترین بیت و برای CAN از 0 تا 63
و برای CAN FD از 0 تا 511. ثبت با glob خودکار ext_*.py
است و این ماژول پس از ext_fuzz558 بار می‌شود؛ mr.py دست
نخورده و قلاب انتساب _HANDLE_STRUCT_ASSIGN_HOOK موجود
در mr.py با زنجیرهٔ قلاب پیشین به کار می‌رود.

D1 نیمه: انتساب Signals و Data و Signals.<signal> پیام
و گروه پارامتر بی‌درنگ هم‌گام می‌شود. مانده: انتساب از
راه نمایهٔ آرایهٔ پیام (msgs(i).Signals.S) و ساختار
Signals جداشده از پیام هم‌گامی ندارد.
D2 نیمه: class و isa و isobject و fieldnames و
properties و disp و copy برای شیءهای VNT درست شد و نام
مستعار جهش Data و Signals را می‌بیند. مانده: حفاظت
ویژگی فقط‌خواندنی پیام جز Database و انتساب ویژگی از
راه alias در همهٔ صورت‌ها کامل نیست.
D3 نیمه: transmitPeriodic و transmitEvent و
transmitConfiguration و replay روی کانال مجازی ساخته
شد. مانده: سخت‌افزار واقعی Vector و NI و Kvaser و
PEAK-System و SocketCAN ساخته نشده است و دورهٔ
periodic با نخ درون فرایند است نه زمان‌بندی سخت‌افزار.
D4 نیمه: receive با OutputFormat برابر 'timetable' و
پیش‌فرض timetable کانال CAN FD و canMessageTimetable و
canFDMessageTimetable و canSignalTimetable ساخته شد.
مانده: ستون Name و Data و Signals سلولی این پیاده‌سازی
است و برابری گونهٔ ستون‌ها با MATLAB زنده وارسی نشده
است.
D5 نیمه: j1939Channel و j1939ParameterGroup و discard و
filterBlockOnly و j1939ParameterGroupTimetable و
j1939SignalTimetable و arxmlDatabase و linDatabase و
linMessageTimetable و canMessageImport و
canSignalImport و blfread و blfwrite و blfinfo ساخته
شد. مانده: XCP و CCP و کانال LIN و
j1939ParameterGroupImport ساخته نشده است؛ ARXML و LDF
و BLF و ASC و TXT زیرمجموعهٔ برچسب‌خورده‌اند و BLF
نوشته‌شده قالب همین پیاده‌سازی است و خواندن BLF واقعی
Vector با فشرده‌سازی و اشیای دیگر تضمین نمی‌شود.
D6 نیمه: سیگنال multiplexed در ناهمخوانی مقدار
Multiplexor با NaN گشوده و در بسته‌بندی نادیده گرفته
می‌شود و ویژگی‌های BA_ با مقدار عددی یا رشته‌ای خوانده
می‌شوند. مانده: چندگانه‌سازی سلسله‌مراتبی و گسترده
(SG_MUL_VAL_) و ویژگی‌های BA_ پیچیده ساخته نشده است.
D7 نیمه: شمارنده‌های کانال با فرستادن همتا تازه
می‌شوند و InitialTimestamp و MessageReceivedFcn و
MessageReceivedFcnCount کار می‌کنند. مانده: callback
در نخ periodic هم‌گام با مفسر نیست و خطای callback
بلعیده و در شمارندهٔ خطا ثبت می‌شود.
D8 جزئی، بی‌پین: startbit پیام CAN FD تا 511 از سند
بلوک CAN FD Pack وریفای شد و میدان‌های ValueTable و
MultiplexorName در signalInfo و VFrameFormat در
messageInfo افزوده شد. مانده‌های برچسب‌خورده: StartBit
گزارش‌شدهٔ big-endian جای کم‌ارزش‌ترین بیت است؛ بریدن
مقدار pack پیمانه‌ای و رمزگذاری بیرون بازه اشباع است؛
receive با شمار متناهی مسدود نمی‌شود؛ ردیف‌های
canChannelList دو کانال مجازی است؛ صورت‌های پیشرفتهٔ
configBusSpeed فروشندگان دیگر ساخته نشده است؛ برابری
عددی با MATLAB زنده وارسی نشده است.
"""

import math
import os
import re
import struct as _struct
import threading
import time
import xml.etree.ElementTree as _ET
from datetime import datetime as _dt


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
    TableArray = H["TableArray"]
    DurationArray = H["DurationArray"]
    DateTimeArray = H["DateTimeArray"]
    cat = "شبکهٔ خودرو"
    CLS = "VNTClass558"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    PREV_HOOK = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)

    CLASS_OF = {
        "canMessage": "can.Message",
        "canChannel": "can.Channel",
        "canDatabase": "can.Database",
        "j1939Channel": "j1939.Channel",
        "j1939ParameterGroup": "j1939.ParameterGroup",
        "arxmlDatabase": "arxmlDatabase",
        "linDatabase": "linDatabase",
    }
    VNT_CLASSES = tuple(CLASS_OF)
    LOCK = threading.RLock()
    CHANS = []          # dicts: state, f, obj, kind
    SIG2MSG = {}        # id(signals dict) -> message dict
    MSG2SIGS = {}       # id(message dict) -> [signals dict]
    AUTO = {}           # id(state) -> periodic/event lists
    CB_ACTIVE = set()
    LAST_IT = [None]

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

    def set_num(f, key, value):
        cur = f.get(key)
        if isinstance(cur, np.ndarray) and cur.size == 1:
            cur.flat[0] = value
        else:
            f[key] = np.array([[float(value)]])

    def add_field(obj, key, value):
        f = fields_of(obj)
        if key not in obj.fields:
            obj.fields.append(key)
        f[key] = value

    def public_fields(v):
        f = fields_of(v)
        return [k for k in f
                if k != CLS and not k.endswith("558")
                and not k.endswith("561")]

    # ---------- bit packing (same convention as 558) ----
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
            else:
                p = p - 15 if p % 8 == 7 else p + 1
        return pos

    def pack_bits(name, data, bits, start, size, order):
        for i, p in enumerate(bit_positions(
                name, start, size, order, len(data))):
            byte, bit = p // 8, p % 8
            if (bits >> i) & 1:
                data[byte] |= (1 << bit)
            else:
                data[byte] &= ~(1 << bit)
        return data

    def unpack_bits(name, data, start, size, order):
        bits = 0
        for i, p in enumerate(bit_positions(
                name, start, size, order, len(data))):
            if (data[p // 8] >> (p % 8)) & 1:
                bits |= (1 << i)
        return bits

    def dlc_of(length):
        return {12: 9, 16: 10, 20: 11, 24: 12, 32: 13,
                48: 14, 64: 15}.get(length, length)

    # ---------- signal encode/decode with mux (D6) -------
    def decode_signal(name, data, sig):
        bits = unpack_bits(name, data, sig["start"],
                           sig["size"], sig["order"])
        if sig.get("valtype") == 1 and sig["size"] == 32:
            return _struct.unpack(
                "<f", _struct.pack("<I", bits & 0xFFFFFFFF))[0]
        if sig.get("valtype") == 2 and sig["size"] == 64:
            return _struct.unpack(
                "<d", _struct.pack("<Q", bits))[0]
        raw = bits
        if sig["signed"] and bits >= (1 << (sig["size"] - 1)):
            raw = bits - (1 << sig["size"])
        return raw * sig["factor"] + sig["offset"]

    def encode_signal(name, data, sig, physical):
        if sig.get("valtype") == 1 and sig["size"] == 32:
            bits = _struct.unpack(
                "<I", _struct.pack("<f", float(physical)))[0]
        elif sig.get("valtype") == 2 and sig["size"] == 64:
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

    def mux_value(name, data, msg_def):
        for sig in msg_def["signals"]:
            if sig.get("mux") == "M":
                return decode_signal(name, data, sig)
        return None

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

    def write_data(f, data):
        cur = f.get("Data")
        if isinstance(cur, np.ndarray) \
                and cur.size == len(data):
            cur[...] = np.array([list(data)],
                                 dtype=cur.dtype) \
                if data else cur
            if cur.dtype != np.uint8:
                f["Data"] = np.array([list(data)],
                                     dtype=np.uint8)
        else:
            f["Data"] = np.array([list(data)],
                                 dtype=np.uint8) if data \
                else np.zeros((1, 0), dtype=np.uint8)

    def signals_struct(name, data, msg_def):
        mv = mux_value(name, data, msg_def)
        pairs = []
        for sig in msg_def["signals"]:
            mux = sig.get("mux")
            if mux and mux != "M" and mv is not None \
                    and float(mux[1:]) != mv:
                pairs.append((sig["name"],
                              np.array([[np.nan]])))
            else:
                pairs.append((sig["name"], np.array(
                    [[decode_signal(name, data, sig)]])))
        return struct_of(pairs) if pairs else \
            StructArray([], [[]])

    def tag_signals(f):
        sig = f.get("Signals")
        if isinstance(sig, StructArray) and sig.shape == (1, 1):
            sd = sig.data[0][0]
            SIG2MSG[id(sd)] = f
            known = MSG2SIGS.setdefault(id(f), [])
            if not any(sd is k for k in known):
                known.append(sd)

    def sync_signals_from_data(name, f):
        msg_def = f.get("MsgDef558")
        if msg_def is None:
            return
        fresh = signals_struct(name, data_bytes(name, f),
                               msg_def)
        cur = f.get("Signals")
        if isinstance(cur, StructArray) \
                and cur.shape == (1, 1) \
                and cur.fields == fresh.fields:
            tag_signals(f)
            # struct assignment may have copied the Signals
            # struct; update every registered copy in place
            for sf in MSG2SIGS.get(id(f), []):
                for key, val in fresh.data[0][0].items():
                    old = sf.get(key)
                    if isinstance(old, np.ndarray) \
                            and old.size == 1:
                        old.flat[0] = val.flat[0]
                    else:
                        sf[key] = val
        else:
            f["Signals"] = fresh
            tag_signals(f)

    def sync_data_from_signals(name, f):
        msg_def = f.get("MsgDef558")
        sig = f.get("Signals")
        if msg_def is None or not isinstance(sig, StructArray):
            return
        sf = fields_of(sig)
        if sf is None:
            return
        data = data_bytes(name, f)
        # multiplexor first, then matching multiplexed
        ordered = sorted(
            msg_def["signals"],
            key=lambda s: 0 if s.get("mux") == "M" else 1)
        mv = None
        for sig_def in ordered:
            if sig_def["name"] not in sf:
                continue
            val = scalar_of(name, sf[sig_def["name"]],
                            sig_def["name"])
            mux = sig_def.get("mux")
            if mux and mux != "M":
                if mv is None:
                    mv = mux_value(name, data, msg_def)
                if mv is not None \
                        and float(mux[1:]) != mv:
                    continue
                if math.isnan(val):
                    continue
            encode_signal(name, data, sig_def, val)
            if mux == "M":
                mv = val
        write_data(f, data)

    def msg_dicts(name, v, classes=("canMessage",)):
        if isinstance(v, StructArray) and v.size >= 1 and \
                all(d.get(CLS) in classes
                    for d in v.flat_column_major()):
            return v.flat_column_major()
        err(name, "پیام CAN باشد (canMessage)")

    def find_msg_def(db, mid, extended):
        for msg in db["messages"]:
            if msg["id"] == mid \
                    and msg["extended"] == bool(extended):
                return msg
        return None

    def apply_database(name, f, db_struct):
        db = fields_of(db_struct).get("Db558")
        if db is None:
            return
        match = find_msg_def(
            db, int(scalar_of(name, f["ID"], "ID")),
            bool(scalar_of(name, f["Extended"], "Extended")))
        if match is not None:
            f["Database"] = db_struct
            f["Db558"] = db
            f["MsgDef558"] = match
            f["Name"] = match["name"]
            if int(scalar_of(name, f["Length"], "Length")) \
                    == match["length"]:
                sync_signals_from_data(name, f)

    # ---------- channel registry / refresh (D7) ----------
    def filter_history(state):
        def part(kind):
            mode = state["filter"][kind][0]
            label = {"all": "Allow All",
                     "only": "Allow Only",
                     "block": "Block All"}[mode]
            return f"{kind} ID Filter: {label}"
        return part("Standard") + " | " + part("Extended")

    def refresh_channel(entry):
        f = entry["f"]
        state = entry["state"]
        if entry["kind"] == "j1939":
            set_num(f, "Running", 1.0 if state["running"]
                    else 0.0)
            set_num(f, "ParameterGroupsAvailable",
                    len(state["queue"]))
            set_num(f, "ParameterGroupsReceived", state["rx"])
            set_num(f, "ParameterGroupsTransmitted",
                    state["tx"])
            set_num(f, "BusSpeed", state["bus_speed"])
            f["FilterPassList"] = cell_col(
                sorted(state["pass"], key=str)) \
                if state["pass"] is not None else cell_col(
                    [m["name"] for m in
                     state["db"]["messages"]])
            f["FilterBlockList"] = cell_col(
                sorted(state["block"], key=str))
            return
        set_num(f, "Running", 1.0 if state["running"] else 0.0)
        set_num(f, "MessagesAvailable", len(state["queue"]))
        set_num(f, "MessagesReceived", state["rx"])
        set_num(f, "MessagesTransmitted", state["tx"])
        f["FilterHistory"] = filter_history(state)
        set_num(f, "BusSpeed", state["bus_speed"])
        set_num(f, "ArbitrationBusSpeed", state["arb_speed"])
        set_num(f, "DataBusSpeed", state["data_speed"])

    def register_channel(obj, kind="can"):
        f = fields_of(obj)
        state = f["State558"] if kind == "can" \
            else f["State561"]
        for entry in CHANS:
            if entry["state"] is state:
                entry["f"] = f
                entry["obj"] = obj
                return entry
        entry = {"state": state, "f": f, "obj": obj,
                 "kind": kind}
        CHANS.append(entry)
        return entry

    def entry_of(name, v, kinds=("can", "j1939")):
        f = fields_of(v)
        if f is None or f.get(CLS) not in (
                "canChannel", "j1939Channel"):
            err(name, "کانال CAN یا J1939 باشد")
        kind = "j1939" if f.get(CLS) == "j1939Channel" \
            else "can"
        if kind not in kinds:
            err(name, "گونهٔ کانال با این تابع نمی‌خواند")
        return register_channel(v, kind)

    def peers_of(entry):
        state = entry["state"]
        out = []
        for other in CHANS:
            if other is entry or other["kind"] != entry["kind"]:
                continue
            ostate = other["state"]
            if entry["kind"] == "can":
                if ostate["protocol"] == state["protocol"] \
                        and ostate["device_norm"] == \
                        state["device_norm"] \
                        and ostate["index"] != state["index"]:
                    out.append(other)
            else:
                if ostate["device_norm"] == \
                        state["device_norm"] \
                        and ostate["index"] != state["index"]:
                    out.append(other)
        return out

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
        sig = f.get("Signals")
        if isinstance(sig, StructArray) \
                and sig.shape == (1, 1):
            g["Signals"] = StructArray(
                sig.fields,
                [[{k: (np.array(v) if isinstance(
                    v, np.ndarray) else v)
                   for k, v in sig.data[0][0].items()}]])
        tag_signals(g)
        return g

    def fire_callback(it, entry):
        f = entry["f"]
        state = entry["state"]
        fcn = f.get("MessageReceivedFcn")
        if fcn is None or isinstance(fcn, np.ndarray) \
                and fcn.size == 0:
            return
        count = f.get("MessageReceivedFcnCount")
        need = int(scalar_of("MessageReceivedFcnCount",
                             count, "count")) \
            if count is not None else 1
        if len(state["queue"]) < max(need, 1):
            return
        key = id(state)
        if key in CB_ACTIVE:
            return
        CB_ACTIVE.add(key)
        try:
            it.call_handle(fcn, [entry["obj"]], 0)
        except Exception:
            set_num(f, "ReceiveErrorCount",
                    scalar_of("callback",
                              f.get("ReceiveErrorCount",
                                    np.zeros((1, 1))),
                              "ReceiveErrorCount") + 1)
        finally:
            CB_ACTIVE.discard(key)
            refresh_channel(entry)

    def deliver(it, sender, msg_f):
        """Queue one CAN message to running peers."""
        state = sender["state"]
        sync_data_from_signals("transmit", msg_f)
        for peer in peers_of(sender):
            pstate = peer["state"]
            if not pstate["running"]:
                continue
            if not filter_passes(pstate, msg_f):
                continue
            got = copy_message(msg_f)
            elapsed = 0.0
            if pstate.get("start_clock") is not None:
                elapsed = time.monotonic() \
                    - pstate["start_clock"]
            got["Timestamp"] = np.array([[elapsed]])
            pstate["queue"].append(got)
            pstate["rx"] += 1
            refresh_channel(peer)
            fire_callback(it, peer)
        state["tx"] += 1
        refresh_channel(sender)

    # ---------- wrapped constructors ---------------------
    def wrap_message(it, a, orig_name):
        obj = ORIG[orig_name](it, a)
        for f in obj.flat_column_major():
            tag_signals(f)
            sync_signals_from_data(orig_name, f)
        return obj

    def can_message561(it, a):
        return wrap_message(it, a, "canMessage")

    def can_fd_message561(it, a):
        return wrap_message(it, a, "canFDMessage")

    def decorate_channel(obj):
        f = fields_of(obj)
        state = f["State558"]
        add_field(obj, "Index",
                  np.array([[float(state["index"])]]))
        add_field(obj, "InitialTimestamp",
                  DateTimeArray([], ncols=1))
        add_field(obj, "MessageReceivedFcn",
                  np.zeros((0, 0)))
        add_field(obj, "MessageReceivedFcnCount",
                  np.array([[1.0]]))
        add_field(obj, "ReceiveErrorCount", np.array([[0.0]]))
        add_field(obj, "TransmitErrorCount",
                  np.array([[0.0]]))
        add_field(obj, "TransceiverName", "N/A")
        add_field(obj, "TransceiverState", "N/A")
        add_field(obj, "NumOfSamples", np.zeros((0, 0)))
        add_field(obj, "SJW", np.zeros((0, 0)))
        add_field(obj, "TSEG1", np.zeros((0, 0)))
        add_field(obj, "TSEG2", np.zeros((0, 0)))
        entry = register_channel(obj, "can")
        refresh_channel(entry)
        return obj

    def can_channel561(it, a):
        return decorate_channel(ORIG["canChannel"](it, a))

    def can_fd_channel561(it, a):
        return decorate_channel(ORIG["canFDChannel"](it, a))

    # ---------- start / stop / transmit / receive --------
    def auto_of(state):
        return AUTO.setdefault(id(state),
                               {"periodic": [], "event": []})

    def periodic_worker(it, entry, reg):
        while True:
            with LOCK:
                if reg not in auto_of(entry["state"])["periodic"] \
                        or not entry["state"]["running"]:
                    return
                wait = reg["next"] - time.monotonic()
            if wait > 0:
                time.sleep(min(wait, 0.05))
                continue
            with LOCK:
                if reg not in auto_of(entry["state"])["periodic"] \
                        or not entry["state"]["running"]:
                    return
                reg["next"] = time.monotonic() + reg["period"]
                deliver(it, entry, reg["msg"])

    def start561(it, a):
        if a and cls_of(a[0]) == "j1939Channel":
            entry = entry_of("start", a[0], ("j1939",))
            state = entry["state"]
            if state["running"]:
                err("start", "کانال از پیش آنلاین است")
            state["running"] = True
            state["start_clock"] = time.monotonic()
            state["rx"] = 0
            state["tx"] = 0
            entry["f"]["InitialTimestamp"] = \
                DateTimeArray([[_dt.now().timestamp()
                                / 86400.0 + 719529.0]])
            refresh_channel(entry)
            return np.zeros((0, 0))
        if not a or cls_of(a[0]) != "canChannel":
            return ORIG["start"](it, a)
        entry = entry_of("start", a[0], ("can",))
        out = ORIG["start"](it, a)
        entry["state"]["rx"] = 0
        entry["state"]["tx"] = 0
        entry["f"]["InitialTimestamp"] = DateTimeArray(
            [[_dt.now().timestamp() / 86400.0 + 719529.0]])
        refresh_channel(entry)
        for reg in list(auto_of(entry["state"])["periodic"]):
            reg["next"] = time.monotonic() + reg["period"]
            if not reg.get("thread") or \
                    not reg["thread"].is_alive():
                reg["thread"] = threading.Thread(
                    target=periodic_worker,
                    args=(it, entry, reg), daemon=True)
                reg["thread"].start()
        return out

    def stop561(it, a):
        if a and cls_of(a[0]) == "j1939Channel":
            entry = entry_of("stop", a[0], ("j1939",))
            entry["state"]["running"] = False
            refresh_channel(entry)
            return np.zeros((0, 0))
        if not a or cls_of(a[0]) != "canChannel":
            return ORIG["stop"](it, a)
        entry = entry_of("stop", a[0], ("can",))
        out = ORIG["stop"](it, a)
        refresh_channel(entry)
        return out

    def transmit561(it, a):
        if len(a) == 2 and cls_of(a[0]) == "j1939Channel":
            return j1939_transmit(it, a)
        if len(a) != 2 or cls_of(a[0]) != "canChannel":
            return ORIG["transmit"](it, a)
        entry = entry_of("transmit", a[0], ("can",))
        state = entry["state"]
        if not state["running"]:
            err("transmit", "کانال آنلاین نیست؛ نخست start")
        with LOCK:
            for msg_f in msg_dicts("transmit", a[1]):
                if msg_f["ProtocolMode"] != state["protocol"]:
                    err("transmit", "ProtocolMode پیام با "
                        "کانال نمی‌خواند")
                deliver(it, entry, msg_f)
        return np.zeros((0, 0))

    def timetable_of(dicts, protocol):
        fd = protocol == "CAN FD"
        names = ["ID", "Extended", "Name", "Data", "Length",
                 "Signals", "Error", "Remote"]
        if fd:
            names = ["ID", "Extended", "Name",
                     "ProtocolMode", "Data", "Length",
                     "DLC", "Signals", "Error", "Remote",
                     "BRS", "ESI"]
        cols = {n: [] for n in names}
        times = []
        for f in dicts:
            times.append(float(scalar_of(
                "receive", f.get("Timestamp",
                                 np.zeros((1, 1))),
                "Timestamp")))
            cols["ID"].append([float(scalar_of(
                "receive", f["ID"], "ID"))])
            cols["Extended"].append([bool(scalar_of(
                "receive", f["Extended"], "Extended"))])
            cols["Name"].append(f.get("Name", ""))
            data = f["Data"]
            cols["Data"].append(
                np.array(data, dtype=np.uint8)
                if isinstance(data, np.ndarray)
                else np.zeros((1, 0), dtype=np.uint8))
            cols["Length"].append([float(scalar_of(
                "receive", f["Length"], "Length"))])
            sig = f.get("Signals")
            cols["Signals"].append(
                sig if isinstance(sig, StructArray)
                else StructArray([], [[]]))
            cols["Error"].append([bool(scalar_of(
                "receive", f.get("Error", np.zeros((1, 1))),
                "Error"))])
            cols["Remote"].append([bool(scalar_of(
                "receive", f.get("Remote", np.zeros((1, 1))),
                "Remote"))])
            if fd:
                cols["ProtocolMode"].append(
                    f.get("ProtocolMode", "CAN FD"))
                cols["DLC"].append([float(dlc_of(int(
                    scalar_of("receive", f["Length"],
                              "Length"))))])
                cols["BRS"].append([bool(scalar_of(
                    "receive", f.get("BRS", np.zeros((1, 1))),
                    "BRS"))])
                cols["ESI"].append([bool(scalar_of(
                    "receive", f.get("ESI", np.zeros((1, 1))),
                    "ESI"))])
        out_cols = []
        for n in names:
            vals = cols[n]
            if n in ("Name", "Data", "Signals",
                     "ProtocolMode"):
                out_cols.append(CellArray(
                    [[v] for v in vals]) if vals
                    else CellArray([], ncols=1))
            elif n in ("Extended", "Error", "Remote",
                       "BRS", "ESI"):
                out_cols.append(np.array(
                    vals, dtype=bool).reshape(-1, 1)
                    if vals else np.zeros((0, 1), dtype=bool))
            else:
                out_cols.append(np.array(
                    vals, dtype=float).reshape(-1, 1)
                    if vals else np.zeros((0, 1)))
        rowtimes = DurationArray(
            [[t / 86400.0] for t in times], "s") if times \
            else DurationArray([], "s", ncols=1)
        return TableArray(names, out_cols, rowtimes=rowtimes)

    def receive561(it, a):
        if a and cls_of(a[0]) == "j1939Channel":
            return j1939_receive(it, a)
        if not a or cls_of(a[0]) != "canChannel":
            return ORIG["receive"](it, a)
        name = "receive"
        entry = entry_of(name, a[0], ("can",))
        state = entry["state"]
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
        fmt = "timetable" if state["protocol"] == "CAN FD" \
            else "message"
        if "OutputFormat" in opts:
            fmt = text_arg(name, opts["OutputFormat"],
                           "OutputFormat",
                           ["message", "timetable"])
        with LOCK:
            n = len(state["queue"]) if math.isinf(count) \
                else min(int(count), len(state["queue"]))
            got = state["queue"][:n]
            state["queue"] = state["queue"][n:]
            db_struct = entry["f"].get("Database")
            if isinstance(db_struct, StructArray) and \
                    cls_of(db_struct) in (
                        "canDatabase", "arxmlDatabase"):
                for msg_f in got:
                    apply_database(name, msg_f, db_struct)
            for msg_f in got:
                sync_signals_from_data(name, msg_f)
                tag_signals(msg_f)
            refresh_channel(entry)
        if fmt == "timetable":
            return timetable_of(got, state["protocol"])
        if not got:
            empty = ORIG["canMessage"](it, [
                np.array([[0.0]]), np.array([[0.0]]),
                np.array([[0.0]])])
            return StructArray(empty.fields, [])
        fields = list(got[0].keys())
        return StructArray(fields, [[g] for g in got])

    def discard561(it, a):
        if len(a) != 1:
            err("discard", "discard(chan) می‌خواهد")
        entry = entry_of("discard", a[0])
        with LOCK:
            entry["state"]["queue"] = []
            refresh_channel(entry)
        return np.zeros((0, 0))

    # ---------- automatic transmission (D3) --------------
    def auto_register(it, name, a, kind):
        LAST_IT[0] = it
        if len(a) < 3:
            err(name, f"{name}(canch,msg,'On'/'Off') می‌خواهد")
        entry = entry_of(name, a[0], ("can",))
        msg_f = msg_dicts(name, a[1])[0]
        state_text = text_arg(name, a[2], "state",
                              ["On", "Off"])
        regs = auto_of(entry["state"])[kind]
        regs[:] = [r for r in regs if r["msg"] is not msg_f]
        if state_text == "On":
            period = 0.5
            if kind == "periodic" and len(a) >= 4:
                period = scalar_of(name, a[3], "period")
                if period <= 0 or not math.isfinite(period):
                    err(name, "period مثبت متناهی باشد")
            reg = {"msg": msg_f, "period": period,
                   "next": time.monotonic() + period,
                   "thread": None}
            regs.append(reg)
            if kind == "periodic" \
                    and entry["state"]["running"]:
                reg["thread"] = threading.Thread(
                    target=periodic_worker,
                    args=(it, entry, reg), daemon=True)
                # worker needs an interpreter for callbacks;
                # it is supplied by start/transmit paths
                reg["thread"].start()
        return np.zeros((0, 0))

    def transmit_periodic(it, a):
        # supply interpreter to any worker started here
        out = auto_register(it, "transmitPeriodic", a, "periodic")
        entry = entry_of("transmitPeriodic", a[0], ("can",))
        for reg in auto_of(entry["state"])["periodic"]:
            if reg.get("thread") and reg["thread"].is_alive() \
                    and reg.get("it") is None:
                reg["it"] = it
        return out

    def transmit_event(it, a):
        return auto_register(it, "transmitEvent", a, "event")

    def transmit_configuration(it, a):
        name = "transmitConfiguration"
        if len(a) != 1:
            err(name, "transmitConfiguration(canch) می‌خواهد")
        entry = entry_of(name, a[0], ("can",))
        auto = auto_of(entry["state"])
        lines = ["Periodic Messages"]
        if auto["periodic"]:
            lines.append("ID  Extended   Name            "
                         "Period  Data")
            for reg in auto["periodic"]:
                f = reg["msg"]
                lines.append(
                    f"{int(scalar_of(name, f['ID'], 'ID'))} "
                    f"{bool(scalar_of(name, f['Extended'], 'Extended'))} "
                    f"{f.get('Name', '')} "
                    f"{reg['period']:.3f} "
                    f"{' '.join(str(int(x)) for x in np.asarray(f['Data']).ravel())}")
        else:
            lines.append("None")
        lines.append("Event Messages")
        if auto["event"]:
            lines.append("ID  Extended   Name            Data")
            for reg in auto["event"]:
                f = reg["msg"]
                lines.append(
                    f"{int(scalar_of(name, f['ID'], 'ID'))} "
                    f"{bool(scalar_of(name, f['Extended'], 'Extended'))} "
                    f"{f.get('Name', '')} "
                    f"{' '.join(str(int(x)) for x in np.asarray(f['Data']).ravel())}")
        else:
            lines.append("None")
        print("\n".join(lines))
        return np.zeros((0, 0))

    def maybe_event_transmit(it, msg_f):
        if it is None:
            return
        for entry in list(CHANS):
            if entry["kind"] != "can":
                continue
            for reg in auto_of(entry["state"])["event"]:
                if reg["msg"] is msg_f \
                        and entry["state"]["running"]:
                    with LOCK:
                        deliver(it, entry, msg_f)

    def replay561(it, a):
        name = "replay"
        if len(a) != 2:
            err(name, "replay(canch,messages) می‌خواهد")
        entry = entry_of(name, a[0], ("can",))
        if not entry["state"]["running"]:
            err(name, "کانال آنلاین نیست؛ نخست start")
        msgs = a[1]
        if isinstance(msgs, TableArray):
            dicts = dicts_from_timetable(name, msgs)
        else:
            dicts = msg_dicts(name, msgs)
        with LOCK:
            for msg_f in dicts:
                deliver(it, entry, copy_message(msg_f))
        return np.zeros((0, 0))

    # ---------- pack / unpack / attach / filters ---------
    def pack561(it, a):
        if a and cls_of(a[0]) == "j1939ParameterGroup":
            # pack into PG Data through a message shim
            f = fields_of(a[0])
            shim = dict(f)
            shim["Length"] = np.array(
                [[float(len(np.asarray(f["Data"]).ravel()))]])
            out = ORIG["pack"](it, [struct_of(
                list(shim.items()))] + list(a[1:]))
            return out
        out = ORIG["pack"](it, a)
        if a and cls_of(a[0]) == "canMessage":
            f = fields_of(a[0])
            sync_signals_from_data("pack", f)
            maybe_event_transmit(it, f)
        return out

    def attach_database561(it, a):
        if len(a) == 2 and cls_of(a[1]) in (
                "arxmlDatabase", "linDatabase"):
            for f in msg_dicts("attachDatabase", a[0]):
                apply_database("attachDatabase", f, a[1])
                sync_signals_from_data("attachDatabase", f)
                tag_signals(f)
            return np.zeros((0, 0))
        out = ORIG["attachDatabase"](it, a)
        if a and isinstance(a[0], StructArray):
            for f in a[0].flat_column_major():
                if f.get(CLS) == "canMessage":
                    sync_signals_from_data(
                        "attachDatabase", f)
                    tag_signals(f)
        return out

    def filter561(orig_name):
        def fn(it, a):
            if a and cls_of(a[0]) == "j1939Channel":
                return j1939_filter(it, a, orig_name)
            out = ORIG[orig_name](it, a)
            if a and cls_of(a[0]) == "canChannel":
                refresh_channel(entry_of(orig_name, a[0],
                                         ("can",)))
            return out
        return fn

    def filter_block_only(it, a):
        if a and cls_of(a[0]) == "j1939Channel":
            return j1939_filter(it, a, "filterBlockOnly")
        err("filterBlockOnly",
            "فقط برای کانال J1939 مستند است")

    def config_bus_speed561(it, a):
        if a and cls_of(a[0]) == "j1939Channel":
            entry = entry_of("configBusSpeed", a[0],
                             ("j1939",))
            if entry["state"]["running"]:
                err("configBusSpeed",
                    "سرعت باس پیش از start تنظیم شود")
            if len(a) != 2:
                err("configBusSpeed",
                    "configBusSpeed(chan,speed) می‌خواهد")
            entry["state"]["bus_speed"] = int_of(
                "configBusSpeed", a[1], "speed", 1)
            refresh_channel(entry)
            return np.zeros((0, 0))
        if len(a) > 3:
            err("configBusSpeed",
                "صورت پیشرفتهٔ فروشندگان دیگر ساخته نشده است")
        out = ORIG["configBusSpeed"](it, a)
        if a and cls_of(a[0]) == "canChannel":
            refresh_channel(entry_of("configBusSpeed", a[0],
                                     ("can",)))
        return out

    def extract561(orig_name):
        def fn(it, a):
            if a and isinstance(a[0], StructArray) \
                    and a[0].size and all(
                        d.get(CLS) == "j1939ParameterGroup"
                        for d in a[0].flat_column_major()):
                return j1939_extract(it, a, orig_name)
            return ORIG[orig_name](it, a)
        return fn

    # ---------- class / isa / disp / copy (D2) -----------
    def class561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            return CLASS_OF[cls_of(a[0])]
        return ORIG["class"](it, a)

    def isa561(it, a):
        if len(a) == 2 and cls_of(a[0]) in VNT_CLASSES:
            wanted = text_of(a[1])
            if wanted is not None:
                ok = wanted == CLASS_OF[cls_of(a[0])] \
                    or wanted == "handle"
                return np.array([[1.0 if ok else 0.0]])
        return ORIG["isa"](it, a)

    def isobject561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            return np.array([[1.0]])
        return ORIG["isobject"](it, a)

    def fieldnames561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["fieldnames"](it, a)

    def properties561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            return CellArray(
                [[n] for n in public_fields(a[0])])
        return ORIG["properties"](it, a)

    def disp561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            obj = a[0]
            f = fields_of(obj)
            print(f"{CLASS_OF[cls_of(obj)]} with properties:")
            for key in public_fields(obj):
                v = f.get(key)
                if isinstance(v, CellArray):
                    text = f"{{{v.shape[0]}x{v.shape[1]} cell}}"
                elif isinstance(v, StructArray):
                    sub = cls_of(v)
                    text = f"[1x1 {CLASS_OF.get(sub, 'struct')}]" \
                        if sub else \
                        f"[{v.shape[0]}x{v.shape[1]} struct]"
                elif isinstance(v, str):
                    text = f"'{v}'"
                elif v is None:
                    text = "[]"
                elif isinstance(v, DateTimeArray):
                    text = "[0x0 datetime]" if v.size == 0 \
                        else "[1x1 datetime]"
                else:
                    arr = np.asarray(v)
                    if arr.size > 8:
                        text = f"[{arr.shape[0]}x" \
                            f"{arr.shape[1]} {arr.dtype}]"
                    elif arr.size == 0:
                        text = "[]"
                    else:
                        text = " ".join(
                            f"{x:g}" for x in
                            arr.astype(float).ravel())
                print(f"    {key}: {text}")
            return np.zeros((0, 0))
        return ORIG["disp"](it, a)

    def copy561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            if len(a) != 1:
                err("copy", "copy(obj) می‌خواهد")
            out = _copy.deepcopy(a[0])
            for f in out.flat_column_major():
                tag_signals(f)
            return out
        return ORIG["copy"](it, a)

    def get561(it, a):
        if a and cls_of(a[0]) in VNT_CLASSES:
            f = fields_of(a[0])
            if len(a) == 1:
                return struct_of([
                    (k, f[k]) for k in public_fields(a[0])])
            key = text_arg("get", a[1], "property")
            if key not in f:
                err("get", f"ویژگی {key} نیست")
            return f[key]
        return ORIG["get"](it, a)

    # ---------- assignment hook (D1/D7) ------------------
    READONLY_MSG = {"Database", "ProtocolMode"}
    READONLY_CHAN = {
        "DeviceVendor", "Device", "DeviceChannelIndex",
        "Index", "DeviceSerialNumber", "ProtocolMode",
        "Running", "MessagesAvailable", "MessagesReceived",
        "MessagesTransmitted", "InitializationAccess",
        "FilterHistory", "BusStatus", "BusSpeed",
        "ArbitrationBusSpeed", "DataBusSpeed",
        "InitialTimestamp", "ReceiveErrorCount",
        "TransmitErrorCount", "ParameterGroupsAvailable",
        "ParameterGroupsReceived",
        "ParameterGroupsTransmitted", "FilterPassList",
        "FilterBlockList"}

    def assign_hook(value, field, val):
        # Signals.<signal> assignment: value is Signals struct
        f = fields_of(value)
        if f is not None and id(f) in SIG2MSG:
            msg_f = SIG2MSG[id(f)]
            if field not in f:
                err("Signals", f"سیگنال {field} نیست")
            old = f[field]
            if isinstance(old, np.ndarray) and old.size == 1 \
                    and text_of(val) is None:
                old.flat[0] = scalar_of("Signals", val, field)
            else:
                f[field] = val
            sync_data_from_signals("Signals", msg_f)
            sync_signals_from_data("Signals", msg_f)
            if LAST_IT[0] is not None:
                maybe_event_transmit(LAST_IT[0], msg_f)
            return value
        cls = f.get(CLS) if f is not None else None
        if cls not in VNT_CLASSES:
            if PREV_HOOK is not None:
                return PREV_HOOK(value, field, val)
            return None
        if cls in ("canMessage", "j1939ParameterGroup"):
            if field in READONLY_MSG:
                err(cls, f"ویژگی {field} فقط‌خواندنی است")
            if field == "Data":
                data_arr = arr_of(cls, val, "Data").ravel()
                length = int(scalar_of(cls, f["Length"],
                                       "Length"))
                if data_arr.size != length:
                    err(cls, "شمار بایت‌های Data با Length "
                        "نمی‌خواند")
                if np.any(data_arr < 0) \
                        or np.any(data_arr > 255) \
                        or np.any(data_arr
                                  != np.round(data_arr)):
                    err(cls, "Data بایت‌های uint8 باشد")
                write_data(f, bytearray(
                    int(x) for x in data_arr))
                sync_signals_from_data(cls, f)
                if LAST_IT[0] is not None:
                    maybe_event_transmit(LAST_IT[0], f)
                return value
            if field == "Signals":
                if not isinstance(val, StructArray):
                    err(cls, "Signals ساختار باشد")
                vf = fields_of(val)
                cur = f.get("Signals")
                if isinstance(cur, StructArray) \
                        and fields_of(cur) is not None:
                    sf = fields_of(cur)
                    for key, v in vf.items():
                        if key in sf:
                            old = sf[key]
                            if isinstance(old, np.ndarray) \
                                    and old.size == 1:
                                old.flat[0] = scalar_of(
                                    cls, v, key)
                            else:
                                sf[key] = v
                else:
                    f["Signals"] = val
                    tag_signals(f)
                sync_data_from_signals(cls, f)
                sync_signals_from_data(cls, f)
                return value
            if field == "Length":
                new_len = int_of(cls, val, "Length", 0)
                old = data_bytes(cls, f)
                data = bytearray(new_len)
                data[:min(new_len, len(old))] = \
                    old[:min(new_len, len(old))]
                f["Length"] = np.array([[float(new_len)]])
                f["DLC"] = np.array([[float(dlc_of(new_len))]])
                write_data(f, data)
                return value
            if field not in f:
                err(cls, f"ویژگی {field} نیست")
            f[field] = val
            return value
        if cls in ("canChannel", "j1939Channel"):
            if field in READONLY_CHAN:
                err(cls, f"ویژگی {field} فقط‌خواندنی است")
            if field == "Database":
                if isinstance(val, np.ndarray) \
                        and val.size == 0:
                    f["Database"] = np.zeros((0, 0))
                    return value
                if cls_of(val) not in (
                        "canDatabase", "arxmlDatabase"):
                    err(cls, "Database پایگاه دادهٔ CAN باشد")
                f["Database"] = val
                return value
            if field == "MessageReceivedFcnCount":
                n = int_of(cls, val, field, 1)
                set_num(f, field, n)
                return value
            if field not in f:
                err(cls, f"ویژگی {field} نیست")
            f[field] = val
            return value
        # databases: UserData only
        if field == "UserData":
            f[field] = val
            return value
        if field not in f:
            err(cls, f"ویژگی {field} نیست")
        err(cls, f"ویژگی {field} فقط‌خواندنی است")

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- timetable conversions (D4/D5) ------------
    def dicts_from_timetable(name, tt):
        if not isinstance(tt, TableArray) \
                or not tt.is_timetable:
            err(name, "timetable پیام CAN باشد")
        cols = dict(zip(tt.names, tt.cols))
        if "ID" not in cols or "Data" not in cols:
            err(name, "timetable ستون‌های ID و Data داشته باشد")
        times = []
        if tt.rowtimes is not None:
            times = [float(r[0]) * 86400.0
                     for r in tt.rowtimes.data]
        dicts = []
        height = tt.height
        for i in range(height):
            data = cols["Data"].data[i][0] \
                if isinstance(cols["Data"], CellArray) \
                else np.asarray(cols["Data"])[i]
            data = np.asarray(data, dtype=np.uint8).ravel()
            ext = bool(np.asarray(cols["Extended"]).ravel()[i]) \
                if "Extended" in cols else False
            name_v = ""
            if "Name" in cols and isinstance(
                    cols["Name"], CellArray):
                name_v = cols["Name"].data[i][0] or ""
            sig = StructArray([], [[]])
            if "Signals" in cols and isinstance(
                    cols["Signals"], CellArray):
                sig = cols["Signals"].data[i][0]
            protocol = "CAN FD" if "ProtocolMode" in cols \
                or len(data) > 8 else "CAN"
            if "ProtocolMode" in cols and isinstance(
                    cols["ProtocolMode"], CellArray):
                protocol = cols["ProtocolMode"].data[i][0] \
                    or protocol
            f = {
                "ProtocolMode": protocol,
                "ID": np.array([[float(np.asarray(
                    cols["ID"]).ravel()[i])]]),
                "Extended": np.array([[1.0 if ext else 0.0]]),
                "Name": name_v,
                "Timestamp": np.array(
                    [[times[i] if i < len(times) else 0.0]]),
                "Data": data.reshape(1, -1),
                "Signals": sig,
                "Length": np.array([[float(len(data))]]),
                "DLC": np.array([[float(dlc_of(len(data)))]]),
                "BRS": np.zeros((1, 1)),
                "ESI": np.zeros((1, 1)),
                "Error": np.zeros((1, 1)),
                "Remote": np.zeros((1, 1)),
                "Database": np.zeros((0, 0)),
                "UserData": np.zeros((0, 0)),
                "Db558": None, "MsgDef558": None,
                CLS: "canMessage",
            }
            tag_signals(f)
            dicts.append(f)
        return dicts

    def message_timetable(name, protocol):
        def fn(it, a):
            if not 1 <= len(a) <= 2:
                err(name, f"{name}(msg[,database]) می‌خواهد")
            if isinstance(a[0], TableArray):
                dicts = dicts_from_timetable(name, a[0])
            else:
                dicts = [copy_message(f) for f in
                         msg_dicts(name, a[0])]
            if len(a) == 2:
                if cls_of(a[1]) not in (
                        "canDatabase", "arxmlDatabase"):
                    err(name, "database پایگاه دادهٔ CAN باشد")
                for f in dicts:
                    apply_database(name, f, a[1])
            for f in dicts:
                sync_signals_from_data(name, f)
            return timetable_of(dicts, protocol)
        return fn

    def signal_timetable_from(name, tt, wanted=None):
        dicts = dicts_from_timetable(name, tt)
        groups = {}
        order = []
        for f in dicts:
            key = f.get("Name") or ""
            if not key:
                continue
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(f)
        if wanted is not None:
            out = {}
            for key in wanted:
                if key not in groups:
                    err(name, f"پیام {key} در timetable نیست")
                out[key] = groups[key]
            groups = out
            order = wanted
        tables = {}
        for key in order:
            rows = groups[key]
            sig_names = []
            for f in rows:
                sig = f.get("Signals")
                if isinstance(sig, StructArray):
                    for sname in sig.fields:
                        if sname not in sig_names:
                            sig_names.append(sname)
            cols = []
            for sname in sig_names:
                vals = []
                for f in rows:
                    sf = fields_of(f.get("Signals")) \
                        if isinstance(f.get("Signals"),
                                      StructArray) else None
                    vals.append([float(scalar_of(
                        name, sf[sname], sname))]
                        if sf is not None and sname in sf
                        else [np.nan])
                cols.append(np.array(vals, dtype=float))
            rowtimes = DurationArray(
                [[scalar_of(name, f["Timestamp"],
                            "Timestamp") / 86400.0]
                 for f in rows], "s") if rows else \
                DurationArray([], "s", ncols=1)
            tables[key] = TableArray(sig_names, cols,
                                     rowtimes=rowtimes)
        return tables, order

    def can_signal_timetable(it, a):
        name = "canSignalTimetable"
        if not 1 <= len(a) <= 2:
            err(name, "canSignalTimetable(msgtimetable"
                "[,msgnames]) می‌خواهد")
        wanted = text_list(name, a[1], "msgnames") \
            if len(a) == 2 else None
        tables, order = signal_timetable_from(
            name, a[0], wanted)
        if wanted is not None and len(wanted) == 1:
            return tables[wanted[0]]
        return struct_of([(k, tables[k]) for k in order]) \
            if order else StructArray([], [[]])

    # ---------- log import: ASC / Kvaser TXT -------------
    def parse_asc(name, path):
        # Vector ASC subset: "<t> <chan> <id>[x] Rx|Tx d <len>
        # <bytes hex...>" and CANFD lines labelled subset.
        frames = []
        with open(path, "r", encoding="utf-8",
                  errors="replace") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 6:
                    continue
                try:
                    stamp = float(parts[0])
                    chan = int(parts[1])
                except ValueError:
                    continue
                idx = 2
                fd = False
                if parts[idx].upper() in ("CANFD", "CAN"):
                    fd = parts[idx].upper() == "CANFD"
                    idx += 1
                if idx >= len(parts):
                    continue
                id_text = parts[idx]
                idx += 1
                extended = id_text.lower().endswith("x")
                try:
                    mid = int(id_text.rstrip("xX"), 16)
                except ValueError:
                    continue
                if idx < len(parts) and parts[idx] in (
                        "Rx", "Tx", "rx", "tx"):
                    idx += 1
                if idx < len(parts) and parts[idx] == "d":
                    idx += 1
                if idx >= len(parts):
                    continue
                try:
                    length = int(parts[idx])
                except ValueError:
                    continue
                idx += 1
                data = []
                for tok in parts[idx:idx + length]:
                    try:
                        data.append(int(tok, 16))
                    except ValueError:
                        break
                if len(data) != length:
                    continue
                frames.append({
                    "time": stamp, "chan": chan, "id": mid,
                    "extended": extended, "data": data,
                    "protocol": "CAN FD" if fd or length > 8
                    else "CAN"})
        return frames

    def parse_kvaser_txt(name, path):
        # Kvaser TXT subset: columns Time Chan ID Flags DLC
        # Data... (hex ID/data) labelled subset.
        frames = []
        with open(path, "r", encoding="utf-8",
                  errors="replace") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 6:
                    continue
                try:
                    stamp = float(parts[0])
                    chan = int(parts[1])
                    mid = int(parts[2], 16)
                except ValueError:
                    continue
                idx = 3
                extended = False
                if idx < len(parts) and not parts[idx].isdigit():
                    extended = "x" in parts[idx].lower() \
                        or "ext" in parts[idx].lower()
                    idx += 1
                if idx >= len(parts):
                    continue
                try:
                    length = int(parts[idx])
                except ValueError:
                    continue
                idx += 1
                data = []
                for tok in parts[idx:idx + length]:
                    try:
                        data.append(int(tok, 16))
                    except ValueError:
                        break
                if len(data) != length:
                    continue
                frames.append({
                    "time": stamp, "chan": chan, "id": mid,
                    "extended": extended, "data": data,
                    "protocol": "CAN FD" if length > 8
                    else "CAN"})
        return frames

    def frames_to_dicts(frames):
        dicts = []
        for fr in frames:
            data = np.array([fr["data"]], dtype=np.uint8) \
                if fr["data"] else np.zeros((1, 0),
                                             dtype=np.uint8)
            f = {
                "ProtocolMode": fr["protocol"],
                "ID": np.array([[float(fr["id"])]]),
                "Extended": np.array(
                    [[1.0 if fr["extended"] else 0.0]]),
                "Name": "",
                "Timestamp": np.array([[fr["time"]]]),
                "Data": data,
                "Signals": StructArray([], [[]]),
                "Length": np.array(
                    [[float(len(fr["data"]))]]),
                "DLC": np.array(
                    [[float(dlc_of(len(fr["data"])))]]),
                "BRS": np.zeros((1, 1)),
                "ESI": np.zeros((1, 1)),
                "Error": np.zeros((1, 1)),
                "Remote": np.zeros((1, 1)),
                "Database": np.zeros((0, 0)),
                "UserData": np.zeros((0, 0)),
                "Db558": None, "MsgDef558": None,
                CLS: "canMessage",
            }
            dicts.append(f)
        return dicts

    def import_frames(name, a, want_signals):
        if len(a) < 2:
            err(name, f"{name}(file,format[,database]) "
                "می‌خواهد")
        path = text_arg(name, a[0], "file")
        fmt = text_arg(name, a[1], "format",
                       ["Vector", "Kvaser"])
        if not os.path.isfile(path):
            err(name, f"فایل یافت نشد: {path}")
        rest = list(a[2:])
        db_struct = None
        if rest and cls_of(rest[0]) in (
                "canDatabase", "arxmlDatabase"):
            db_struct = rest[0]
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputFormat"])
        out_fmt = "timetable" if want_signals else "message"
        if "OutputFormat" in opts:
            out_fmt = text_arg(name, opts["OutputFormat"],
                               "OutputFormat",
                               ["message", "timetable"])
        frames = parse_asc(name, path) if fmt == "Vector" \
            else parse_kvaser_txt(name, path)
        if not frames:
            err(name, "هیچ قاب CAN در فایل خوانده نشد "
                "(زیرمجموعهٔ ASC/TXT این پیاده‌سازی)")
        dicts = frames_to_dicts(frames)
        if db_struct is not None:
            for f in dicts:
                apply_database(name, f, db_struct)
                sync_signals_from_data(name, f)
        protocol = "CAN FD" if any(
            f["ProtocolMode"] == "CAN FD" for f in dicts) \
            else "CAN"
        if want_signals:
            if db_struct is None:
                err(name, "canSignalImport پایگاه داده "
                    "می‌خواهد")
            tt = timetable_of(dicts, protocol)
            tables, order = signal_timetable_from(name, tt)
            return struct_of([(k, tables[k]) for k in order]) \
                if order else StructArray([], [[]])
        if out_fmt == "timetable":
            return timetable_of(dicts, protocol)
        fields = list(dicts[0].keys())
        return StructArray(fields, [[d] for d in dicts])

    def can_message_import(it, a):
        return import_frames("canMessageImport", a, False)

    def can_signal_import(it, a):
        return import_frames("canSignalImport", a, True)

    # ---------- BLF subset -------------------------------
    # Labelled subset: "LOGG" signature file with one
    # container of CAN/CAN FD objects in this
    # implementation's layout; not a guarantee for real
    # Vector BLF files (compression/other objects).
    BLF_MAGIC = b"LOGG"
    BLF_OBJ = b"LOBJ"

    def blf_write(it, a):
        name = "blfwrite"
        if len(a) != 4:
            err(name, "blfwrite(blfFile,data,chanID,prot) "
                "می‌خواهد")
        path = text_arg(name, a[0], "blfFile")
        if os.path.exists(path):
            err(name, "blfwrite فقط فایل تازه می‌نویسد؛ "
                "فایل موجود بازنویسی نمی‌شود")
        tables = a[1]
        if isinstance(tables, CellArray):
            tables = tables.flat_column_major()
        else:
            tables = [tables]
        chan_ids = arr_of(name, a[2], "chanID").ravel()
        prots = text_list(name, a[3], "prot")
        if len(prots) == 1:
            prots = prots * len(tables)
        if len(chan_ids) == 1:
            chan_ids = np.repeat(chan_ids, len(tables))
        if len(tables) != len(chan_ids) \
                or len(tables) != len(prots):
            err(name, "شمار data و chanID و prot برابر باشد")
        records = []
        for tt, chan, prot in zip(tables, chan_ids, prots):
            protocol = text_arg(name, prot, "prot",
                                ["CAN", "CAN FD", "LIN"])
            if protocol == "LIN":
                err(name, "نوشتن LIN در BLF پشتیبانی نمی‌شود")
            for f in dicts_from_timetable(name, tt):
                records.append((int(chan), protocol, f))
        with open(path, "wb") as fh:
            fh.write(BLF_MAGIC)
            fh.write(_struct.pack("<II", 1, len(records)))
            for chan, protocol, f in records:
                data = bytes(int(x) for x in
                             np.asarray(f["Data"]).ravel())
                fh.write(BLF_OBJ)
                fh.write(_struct.pack(
                    "<dIBBH", scalar_of(name, f["Timestamp"],
                                        "Timestamp"),
                    int(scalar_of(name, f["ID"], "ID")),
                    1 if scalar_of(name, f["Extended"],
                                   "Extended") else 0,
                    1 if protocol == "CAN FD" else 0,
                    chan))
                fh.write(_struct.pack("<H", len(data)))
                fh.write(data)
        return np.zeros((0, 0))

    def blf_parse(name, path):
        if not os.path.isfile(path):
            err(name, f"فایل یافت نشد: {path}")
        with open(path, "rb") as fh:
            blob = fh.read()
        if not blob.startswith(BLF_MAGIC):
            err(name, "امضای BLF (LOGG) یافت نشد")
        if len(blob) < 12:
            err(name, "فایل BLF ناقص است")
        version, count = _struct.unpack_from("<II", blob, 4)
        if version != 1:
            err(name, "این BLF زیرمجموعهٔ خواندنی این "
                "پیاده‌سازی نیست (فشرده‌سازی یا اشیای "
                "Vector دیگر پشتیبانی نمی‌شود)")
        records = []
        off = 12
        for _ in range(count):
            if blob[off:off + 4] != BLF_OBJ:
                err(name, "شیء BLF ناشناخته؛ زیرمجموعهٔ این "
                    "پیاده‌سازی نیست")
            off += 4
            stamp, mid, ext, fd, chan = _struct.unpack_from(
                "<dIBBH", blob, off)
            off += _struct.calcsize("<dIBBH")
            length = _struct.unpack_from("<H", blob, off)[0]
            off += 2
            data = list(blob[off:off + length])
            off += length
            records.append({
                "time": stamp, "chan": chan, "id": mid,
                "extended": bool(ext), "data": data,
                "protocol": "CAN FD" if fd else "CAN"})
        return records

    def blf_read(it, a):
        name = "blfread"
        if not a:
            err(name, "blfread(blfFile[,chanID]) می‌خواهد")
        path = text_arg(name, a[0], "blfFile")
        rest = list(a[1:])
        chan_id = None
        if rest and text_of(rest[0]) is None:
            chan_id = int_of(name, rest[0], "chanID", 1)
            rest = rest[1:]
        opts = opts_of(name, rest,
                       ["Database", "ProtocolMode", "CANID"])
        records = blf_parse(name, path)
        if "CANID" in opts:
            wanted = set(int(x) for x in arr_of(
                name, opts["CANID"], "CANID").ravel())
            records = [r for r in records
                       if r["id"] in wanted]
        db_struct = opts.get("Database")
        chans = sorted(set(r["chan"] for r in records)) \
            or [1]

        def table_for(chan):
            dicts = frames_to_dicts(
                [r for r in records if r["chan"] == chan])
            if db_struct is not None and cls_of(db_struct) \
                    in ("canDatabase", "arxmlDatabase"):
                for f in dicts:
                    apply_database(name, f, db_struct)
                    sync_signals_from_data(name, f)
            protocol = "CAN FD" if any(
                f["ProtocolMode"] == "CAN FD" for f in dicts) \
                else "CAN"
            return timetable_of(dicts, protocol)

        if chan_id is not None:
            return table_for(chan_id)
        return CellArray([[table_for(c)] for c in chans])

    def blf_info(it, a):
        name = "blfinfo"
        if len(a) != 1:
            err(name, "blfinfo(blfFile) می‌خواهد")
        path = text_arg(name, a[0], "blfFile")
        records = blf_parse(name, path)
        chans = sorted(set(r["chan"] for r in records))
        chan_table = TableArray(
            ["ChannelID", "Protocol", "Objects"],
            [np.array([[float(c)] for c in chans])
             if chans else np.zeros((0, 1)),
             cell_col(["CAN FD" if any(
                 r["protocol"] == "CAN FD" for r in records
                 if r["chan"] == c) else "CAN"
                 for c in chans]),
             np.array([[float(sum(
                 1 for r in records if r["chan"] == c))]
                 for c in chans]) if chans
             else np.zeros((0, 1))])
        times = [r["time"] for r in records]
        base = 719529.0
        return struct_of([
            ("Name", os.path.basename(path)),
            ("Objects", np.array([[float(len(records))]])),
            ("StartTime", DateTimeArray(
                [[base + (min(times) if times else 0)
                  / 86400.0]])),
            ("EndTime", DateTimeArray(
                [[base + (max(times) if times else 0)
                  / 86400.0]])),
            ("ChannelList", chan_table),
        ])

    # ---------- ARXML / LIN databases (D5 subset) --------
    def local(tag):
        return tag.rsplit("}", 1)[-1]

    def child_text(elem, wanted):
        for child in elem.iter():
            if local(child.tag) == wanted and child.text:
                return child.text.strip()
        return ""

    def arxml_database(it, a):
        name = "arxmlDatabase"
        if len(a) != 1:
            err(name, "arxmlDatabase(file.arxml) می‌خواهد")
        path = text_arg(name, a[0], "file")
        if not path.lower().endswith(".arxml"):
            err(name, "پسوند .arxml باشد")
        if not os.path.isfile(path):
            err(name, f"فایل یافت نشد: {path}")
        try:
            root = _ET.parse(path).getroot()
        except _ET.ParseError:
            err(name, "ARXML خوانا نیست")
        # subset: CAN-FRAME / I-SIGNAL-I-PDU / I-SIGNAL with
        # SHORT-NAME, LENGTH, CAN-ID / IDENTIFIER, mappings
        # carrying START-POSITION; linear compu methods
        # with factor/offset when present.
        frames = {}
        pdus = {}
        signals = {}
        for elem in root.iter():
            kind = local(elem.tag)
            short = ""
            for child in elem:
                if local(child.tag) == "SHORT-NAME":
                    short = (child.text or "").strip()
            if not short:
                continue
            if kind in ("CAN-FRAME", "FRAME"):
                frames[short] = elem
            elif kind in ("I-SIGNAL-I-PDU", "ISIGNALIPDU",
                          "PDU"):
                pdus[short] = elem
            elif kind in ("I-SIGNAL", "ISIGNAL", "SIGNAL"):
                signals[short] = elem
        messages = []
        frame_rows = []
        for fname, felem in frames.items():
            length_text = child_text(felem, "FRAME-LENGTH") \
                or child_text(felem, "LENGTH")
            length = int(float(length_text)) \
                if length_text else 8
            id_text = child_text(felem, "CAN-IDENTIFIER") \
                or child_text(felem, "IDENTIFIER") \
                or child_text(felem, "CAN-ID")
            mid = int(id_text, 0) if id_text else 0
            extended = mid > 2047
            sig_defs = []
            for elem in felem.iter():
                if local(elem.tag) not in (
                        "I-SIGNAL-TO-I-PDU-MAPPING",
                        "SIGNAL-MAPPING", "MAPPING"):
                    continue
                sname = child_text(elem, "I-SIGNAL-REF") \
                    or child_text(elem, "SIGNAL-REF") \
                    or child_text(elem, "SHORT-NAME")
                sname = sname.rsplit("/", 1)[-1]
                start_text = child_text(elem, "START-POSITION")
                start = int(float(start_text)) \
                    if start_text else 0
                size = 8
                factor, offset = 1.0, 0.0
                selem = signals.get(sname)
                if selem is not None:
                    size_text = child_text(selem, "LENGTH")
                    if size_text:
                        size = int(float(size_text))
                    f_text = child_text(selem, "FACTOR")
                    o_text = child_text(selem, "OFFSET")
                    if f_text:
                        factor = float(f_text)
                    if o_text:
                        offset = float(o_text)
                sig_defs.append({
                    "name": sname, "start": start,
                    "start_dbc": start, "size": size,
                    "order": "LittleEndian", "signed": False,
                    "factor": factor, "offset": offset,
                    "minimum": 0.0, "maximum": 0.0,
                    "units": "", "rx": [], "mux": None,
                    "comment": "", "valtype": 0,
                    "value_table": []})
            messages.append({
                "raw_id": mid, "id": mid,
                "extended": extended, "name": fname,
                "length": length, "sender": "",
                "signals": sig_defs, "comment": "",
                "protocol": "CAN FD" if length > 8 else "CAN"})
            frame_rows.append((fname, mid, extended, length))
        if not messages:
            err(name, "هیچ قاب CAN در ARXML یافت نشد "
                "(زیرمجموعهٔ ISignalIPDU این پیاده‌سازی)")
        db = {"nodes": [], "node_comments": {},
              "messages": messages, "attributes": {}}
        frame_table = TableArray(
            ["Name", "Path", "ID", "Extended", "StartBit",
             "Length", "ByteOrder", "PDU", "FrameTriggering"],
            [cell_col([r[0] for r in frame_rows]),
             cell_col([path] * len(frame_rows)),
             np.array([[float(r[1])] for r in frame_rows]),
             np.array([[bool(r[2])] for r in frame_rows],
                      dtype=bool),
             np.zeros((len(frame_rows), 1)),
             np.array([[float(r[3])] for r in frame_rows]),
             cell_col(["LittleEndian"] * len(frame_rows)),
             cell_col([""] * len(frame_rows)),
             cell_col([""] * len(frame_rows))])
        can_struct = struct_of([
            ("Frame", frame_table),
            ("PDU", struct_of([(
                "ISignalIPDU", TableArray(
                    ["Name", "Frame", "ISignal", "StartBit",
                     "Length", "ByteOrder"],
                    [cell_col([r[0] for r in frame_rows]),
                     cell_col([r[0] for r in frame_rows]),
                     cell_col([""] * len(frame_rows)),
                     np.zeros((len(frame_rows), 1)),
                     np.array([[float(r[3])]
                               for r in frame_rows]),
                     cell_col(["LittleEndian"]
                              * len(frame_rows))]))])),
            ("ISignal", TableArray(
                ["Name", "CompuMethod", "StartBit", "Length",
                 "ByteOrder", "BaseType", "Unit", "PDU",
                 "SystemSignal"],
                [cell_col([s["name"] for m in messages
                           for s in m["signals"]]),
                 cell_col([""] * sum(
                     len(m["signals"]) for m in messages)),
                 np.array([[float(s["start"])]
                           for m in messages
                           for s in m["signals"]])
                 if any(m["signals"] for m in messages)
                 else np.zeros((0, 1)),
                 np.array([[float(s["size"])]
                           for m in messages
                           for s in m["signals"]])
                 if any(m["signals"] for m in messages)
                 else np.zeros((0, 1)),
                 cell_col(["LittleEndian"] * sum(
                     len(m["signals"]) for m in messages)),
                 cell_col(["uint8"] * sum(
                     len(m["signals"]) for m in messages)),
                 cell_col([""] * sum(
                     len(m["signals"]) for m in messages)),
                 cell_col([""] * sum(
                     len(m["signals"]) for m in messages)),
                 cell_col([""] * sum(
                     len(m["signals"]) for m in messages))]))])
        base = os.path.splitext(os.path.basename(path))[0]
        return struct_of([
            ("Name", base),
            ("Path", os.path.abspath(path)),
            ("CAN", can_struct),
            ("Messages", cell_col(
                [m["name"] for m in messages])),
            ("UserData", np.zeros((0, 0))),
            ("Db558", db),
            (CLS, "arxmlDatabase"),
        ])

    def lin_database(it, a):
        name = "linDatabase"
        if len(a) != 1:
            err(name, "linDatabase(file.ldf) می‌خواهد")
        path = text_arg(name, a[0], "file")
        if not path.lower().endswith(".ldf"):
            err(name, "پسوند .ldf باشد")
        if not os.path.isfile(path):
            err(name, f"فایل یافت نشد: {path}")
        with open(path, "r", encoding="utf-8",
                  errors="replace") as fh:
            text = fh.read()
        # LDF subset: Signals { name: size, init, node; }
        # Frames { name: id, node, length { sig, offset; } }
        sig_sizes = {}
        sig_block = re.search(r"Signals\s*\{(.*?)\n\}",
                              text, re.S)
        if sig_block:
            for m in re.finditer(
                    r"(\w+)\s*:\s*(\d+)\s*,", sig_block.group(1)):
                sig_sizes[m.group(1)] = int(m.group(2))
        messages = []
        frames_block = re.search(r"Frames\s*\{(.*)\}\s*$",
                                 text, re.S)
        body = frames_block.group(1) if frames_block else text
        for m in re.finditer(
                r"(\w+)\s*:\s*(0x[0-9a-fA-F]+|\d+)\s*,\s*\w+"
                r"\s*,\s*(\d+)\s*\{(.*?)\}", body, re.S):
            fname, fid, length, inner = m.groups()
            sig_defs = []
            for sm in re.finditer(r"(\w+)\s*,\s*(\d+)\s*;",
                                  inner):
                sname, offset = sm.groups()
                sig_defs.append({
                    "name": sname, "start": int(offset),
                    "start_dbc": int(offset),
                    "size": sig_sizes.get(sname, 8),
                    "order": "LittleEndian", "signed": False,
                    "factor": 1.0, "offset": 0.0,
                    "minimum": 0.0, "maximum": 0.0,
                    "units": "", "rx": [], "mux": None,
                    "comment": "", "valtype": 0,
                    "value_table": []})
            messages.append({
                "raw_id": int(fid, 0), "id": int(fid, 0),
                "extended": False, "name": fname,
                "length": int(length), "sender": "",
                "signals": sig_defs, "comment": "",
                "protocol": "CAN"})
        if not messages:
            err(name, "هیچ قاب LIN در LDF یافت نشد "
                "(زیرمجموعهٔ LDF این پیاده‌سازی)")
        db = {"nodes": [], "node_comments": {},
              "messages": messages, "attributes": {}}
        base = os.path.splitext(os.path.basename(path))[0]
        return struct_of([
            ("Name", base),
            ("Path", os.path.abspath(path)),
            ("Frames", cell_col([m["name"] for m in messages])),
            ("Messages", cell_col(
                [m["name"] for m in messages])),
            ("UserData", np.zeros((0, 0))),
            ("Db558", db),
            (CLS, "linDatabase"),
        ])

    def lin_message_timetable(it, a):
        name = "linMessageTimetable"
        if len(a) != 2 or cls_of(a[1]) != "linDatabase":
            err(name, "linMessageTimetable(tt,linDb) می‌خواهد")
        dicts = dicts_from_timetable(name, a[0])
        db = fields_of(a[1])["Db558"]
        for f in dicts:
            match = find_msg_def(
                db, int(scalar_of(name, f["ID"], "ID")), False)
            if match is not None:
                f["MsgDef558"] = match
                f["Name"] = match["name"]
                sync_signals_from_data(name, f)
        return timetable_of(dicts, "CAN")

    # ---------- J1939 (D5) -------------------------------
    def pgn_of(mid):
        pf = (mid >> 16) & 0xFF
        ps = (mid >> 8) & 0xFF
        return ((mid >> 24) & 0x3) << 16 | pf << 8 | \
            (ps if pf >= 240 else 0)

    def j1939_channel(it, a):
        name = "j1939Channel"
        if len(a) < 3 or cls_of(a[0]) != "canDatabase":
            err(name, "j1939Channel(db,vendor,device[,index]) "
                "می‌خواهد")
        vendor = text_arg(name, a[1], "vendor")
        device = text_arg(name, a[2], "device")
        index = int_of(name, a[3], "index", 1) \
            if len(a) >= 4 else 1
        if vendor.lower() != "mathworks":
            err(name, "سخت‌افزار J1939 در این محیط نیست؛ "
                "فقط کانال مجازی MathWorks ساخته شده است")
        device_norm = device.lower().replace("_", " ").strip()
        if not device_norm.startswith("virtual"):
            err(name, "دستگاه مجازی MathWorks باشد")
        if index not in (1, 2):
            err(name, "کانال مجازی شاخص 1 یا 2 دارد")
        db = fields_of(a[0])["Db558"]
        state = {"running": False, "queue": [], "rx": 0,
                 "tx": 0, "bus_speed": 250000,
                 "device_norm": device_norm, "index": index,
                 "start_clock": None, "db": db,
                 "db_struct": a[0], "pass": None,
                 "block": set()}
        obj = struct_of([
            ("DeviceVendor", "MathWorks"),
            ("Device", device),
            ("DeviceChannelIndex", np.array([[float(index)]])),
            ("Index", np.array([[float(index)]])),
            ("DeviceSerialNumber", np.array([[0.0]])),
            ("Running", np.array([[0.0]])),
            ("ParameterGroupsAvailable", np.array([[0.0]])),
            ("ParameterGroupsReceived", np.array([[0.0]])),
            ("ParameterGroupsTransmitted", np.array([[0.0]])),
            ("FilterPassList", cell_col(
                [m["name"] for m in db["messages"]])),
            ("FilterBlockList", cell_col([])),
            ("InitializationAccess", np.array([[1.0]])),
            ("InitialTimestamp", DateTimeArray([], ncols=1)),
            ("SilentMode", np.array([[0.0]])),
            ("BusStatus", "N/A"),
            ("TransceiverName", "N/A"),
            ("BusSpeed", np.array([[250000.0]])),
            ("Database", a[0]),
            ("UserData", np.zeros((0, 0))),
            ("State561", state),
            (CLS, "j1939Channel"),
        ])
        entry = register_channel(obj, "j1939")
        refresh_channel(entry)
        return obj

    def make_pg(db_struct, msg_def, data=None, stamp=0.0):
        mid = msg_def["id"]
        length = msg_def["length"]
        raw = bytearray(length)
        if data is not None:
            raw[:min(length, len(data))] = \
                data[:min(length, len(data))]
        f = {
            "Name": msg_def["name"],
            "PGN": np.array([[float(pgn_of(mid))]]),
            "Priority": np.array(
                [[float((mid >> 26) & 0x7)]]),
            "SourceAddress": np.array(
                [[float(mid & 0xFF)]]),
            "DestinationAddress": np.array(
                [[float((mid >> 8) & 0xFF)]]),
            "Timestamp": np.array([[float(stamp)]]),
            "Data": np.array([list(raw)], dtype=np.uint8)
            if length else np.zeros((1, 0), dtype=np.uint8),
            "Signals": StructArray([], [[]]),
            "Length": np.array([[float(length)]]),
            "ID": np.array([[float(mid)]]),
            "Extended": np.array([[1.0]]),
            "Database": db_struct,
            "UserData": np.zeros((0, 0)),
            "Db558": fields_of(db_struct)["Db558"]
            if db_struct is not None else None,
            "MsgDef558": msg_def,
            CLS: "j1939ParameterGroup",
        }
        sync_signals_from_data("j1939ParameterGroup", f)
        tag_signals(f)
        return struct_of(list(f.items()))

    def j1939_parameter_group(it, a):
        name = "j1939ParameterGroup"
        if len(a) != 2 or cls_of(a[0]) != "canDatabase":
            err(name, "j1939ParameterGroup(db,pgname) "
                "می‌خواهد")
        pg_name = text_arg(name, a[1], "pgname")
        db = fields_of(a[0])["Db558"]
        for msg in db["messages"]:
            if msg["name"] == pg_name:
                return make_pg(a[0], msg)
        err(name, "گروه پارامتر در پایگاه داده یافت نشد")

    def j1939_filter(it, a, orig_name):
        name = orig_name
        entry = entry_of(name, a[0], ("j1939",))
        state = entry["state"]
        if orig_name == "filterAllowAll":
            state["pass"] = None
            state["block"] = set()
        else:
            if len(a) != 2:
                err(name, f"{name}(chan,pgname) می‌خواهد")
            names = text_list(name, a[1], "pgname")
            known = {m["name"] for m in state["db"]["messages"]}
            for pg_name in names:
                if pg_name not in known:
                    err(name, f"گروه پارامتر {pg_name} نیست")
            if orig_name == "filterAllowOnly":
                state["pass"] = set(names)
            elif orig_name == "filterBlockOnly":
                state["block"] = set(names)
            elif orig_name == "filterBlockAll":
                state["pass"] = set()
        refresh_channel(entry)
        return np.zeros((0, 0))

    def j1939_transmit(it, a):
        name = "transmit"
        entry = entry_of(name, a[0], ("j1939",))
        state = entry["state"]
        if not state["running"]:
            err(name, "کانال آنلاین نیست؛ نخست start")
        pgs = msg_dicts(name, a[1],
                        ("j1939ParameterGroup",))
        with LOCK:
            for pg in pgs:
                sync_data_from_signals(name, pg)
                for peer in peers_of(entry):
                    pstate = peer["state"]
                    if not pstate["running"]:
                        continue
                    if pstate["pass"] is not None \
                            and pg["Name"] not in pstate["pass"]:
                        continue
                    if pg["Name"] in pstate["block"]:
                        continue
                    got = copy_message(pg)
                    elapsed = 0.0
                    if pstate.get("start_clock") is not None:
                        elapsed = time.monotonic() \
                            - pstate["start_clock"]
                    got["Timestamp"] = np.array([[elapsed]])
                    pstate["queue"].append(got)
                    pstate["rx"] += 1
                    refresh_channel(peer)
                state["tx"] += 1
            refresh_channel(entry)
        return np.zeros((0, 0))

    def pg_timetable(dicts):
        names = ["Name", "PGN", "Priority", "SourceAddress",
                 "DestinationAddress", "Data", "Signals"]
        cols = [
            cell_col([f["Name"] for f in dicts]),
            np.array([[scalar_of("receive", f["PGN"], "PGN")]
                      for f in dicts]) if dicts
            else np.zeros((0, 1)),
            np.array([[scalar_of("receive", f["Priority"],
                                 "Priority")]
                      for f in dicts]) if dicts
            else np.zeros((0, 1)),
            np.array([[scalar_of("receive",
                                 f["SourceAddress"],
                                 "SourceAddress")]
                      for f in dicts]) if dicts
            else np.zeros((0, 1)),
            np.array([[scalar_of("receive",
                                 f["DestinationAddress"],
                                 "DestinationAddress")]
                      for f in dicts]) if dicts
            else np.zeros((0, 1)),
            CellArray([[np.array(f["Data"], dtype=np.uint8)]
                       for f in dicts]) if dicts
            else CellArray([], ncols=1),
            CellArray([[f["Signals"]] for f in dicts])
            if dicts else CellArray([], ncols=1),
        ]
        rowtimes = DurationArray(
            [[scalar_of("receive", f["Timestamp"],
                        "Timestamp") / 86400.0]
             for f in dicts], "s") if dicts else \
            DurationArray([], "s", ncols=1)
        return TableArray(names, cols, rowtimes=rowtimes)

    def j1939_receive(it, a):
        name = "receive"
        entry = entry_of(name, a[0], ("j1939",))
        state = entry["state"]
        if not state["running"]:
            err(name, "کانال آنلاین نیست؛ نخست start")
        count = math.inf
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None:
            count = scalar_of(name, rest[0], "count")
            rest = rest[1:]
        opts = opts_of(name, rest, ["OutputFormat"])
        fmt = "message"
        if "OutputFormat" in opts:
            fmt = text_arg(name, opts["OutputFormat"],
                           "OutputFormat",
                           ["message", "timetable"])
        with LOCK:
            n = len(state["queue"]) if math.isinf(count) \
                else min(int(count), len(state["queue"]))
            got = state["queue"][:n]
            state["queue"] = state["queue"][n:]
            for pg in got:
                sync_signals_from_data(name, pg)
                tag_signals(pg)
            refresh_channel(entry)
        if fmt == "timetable":
            return pg_timetable(got)
        if not got:
            template = make_pg(state["db_struct"],
                               state["db"]["messages"][0]) \
                if state["db"]["messages"] else None
            fields = template.fields if template else []
            return StructArray(fields, [])
        fields = list(got[0].keys())
        return StructArray(fields, [[g] for g in got])

    def j1939_extract(it, a, orig_name):
        name = orig_name
        dicts = a[0].flat_column_major()
        fields = a[0].fields
        if orig_name == "extractAll":
            if len(a) != 2:
                err(name, "extractAll(pg,pgname) می‌خواهد")
            wanted = text_list(name, a[1], "pgname")
            got = [d for d in dicts if d["Name"] in wanted]
            rest = [d for d in dicts
                    if d["Name"] not in wanted]
            return multi_out(it, [
                StructArray(fields, [[d] for d in got])
                if got else StructArray(fields, []),
                StructArray(fields, [[d] for d in rest])
                if rest else StructArray(fields, [])])
        if orig_name == "extractTime":
            t0 = scalar_of(name, a[1], "starttime")
            t1 = scalar_of(name, a[2], "endtime")
            got = [d for d in dicts
                   if t0 <= scalar_of(name, d["Timestamp"],
                                      "Timestamp") <= t1]
            return StructArray(fields, [[d] for d in got]) \
                if got else StructArray(fields, [])
        # extractRecent
        groups = {}
        for d in dicts:
            groups.setdefault(d["Name"], []).append(d)
        got = [max(g, key=lambda d: scalar_of(
            name, d["Timestamp"], "Timestamp"))
            for g in groups.values()]
        return StructArray(fields, [[d] for d in got]) \
            if got else StructArray(fields, [])

    def j1939_pg_timetable(it, a):
        name = "j1939ParameterGroupTimetable"
        if not 1 <= len(a) <= 2:
            err(name, f"{name}(msg[,database]) می‌خواهد")
        if isinstance(a[0], TableArray):
            if len(a) != 2 or cls_of(a[1]) != "canDatabase":
                err(name, "با timetable پایگاه داده می‌خواهد")
            db = fields_of(a[1])["Db558"]
            dicts = []
            for f in dicts_from_timetable(name, a[0]):
                match = None
                for msg in db["messages"]:
                    if pgn_of(msg["id"]) == pgn_of(int(
                            scalar_of(name, f["ID"], "ID"))):
                        match = msg
                        break
                if match is None:
                    continue
                pg = fields_of(make_pg(
                    a[1], match,
                    data=bytearray(int(x) for x in
                                   np.asarray(
                                       f["Data"]).ravel()),
                    stamp=scalar_of(name, f["Timestamp"],
                                    "Timestamp")))
                dicts.append(pg)
            return pg_timetable(dicts)
        dicts = [copy_message(f) for f in msg_dicts(
            name, a[0], ("j1939ParameterGroup",))]
        return pg_timetable(dicts)

    def j1939_signal_timetable(it, a):
        name = "j1939SignalTimetable"
        if not 1 <= len(a) <= 2:
            err(name, f"{name}(pgtt[,pgnames]) می‌خواهد")
        tt = a[0]
        if not isinstance(tt, TableArray) \
                or "Signals" not in tt.names:
            err(name, "timetable گروه پارامتر باشد")
        cols = dict(zip(tt.names, tt.cols))
        times = [float(r[0]) * 86400.0
                 for r in tt.rowtimes.data] \
            if tt.rowtimes is not None else []
        groups = {}
        order = []
        for i in range(tt.height):
            pg_name = cols["Name"].data[i][0]
            if pg_name not in groups:
                groups[pg_name] = []
                order.append(pg_name)
            groups[pg_name].append(
                (times[i] if i < len(times) else 0.0,
                 cols["Signals"].data[i][0]))
        wanted = text_list(name, a[1], "pgnames") \
            if len(a) == 2 else None
        if wanted is not None:
            order = wanted
        tables = {}
        for key in order:
            if key not in groups:
                err(name, f"گروه پارامتر {key} نیست")
            rows = groups[key]
            sig_names = []
            for _, sig in rows:
                if isinstance(sig, StructArray):
                    for sname in sig.fields:
                        if sname not in sig_names:
                            sig_names.append(sname)
            cols_out = []
            for sname in sig_names:
                cols_out.append(np.array(
                    [[float(scalar_of(
                        name, fields_of(sig)[sname], sname))]
                     if isinstance(sig, StructArray)
                     and sname in fields_of(sig) else [np.nan]
                     for _, sig in rows], dtype=float))
            tables[key] = TableArray(
                sig_names, cols_out,
                rowtimes=DurationArray(
                    [[t / 86400.0] for t, _ in rows], "s"))
        if wanted is not None and len(wanted) == 1:
            return tables[wanted[0]]
        return struct_of([(k, tables[k]) for k in order]) \
            if order else StructArray([], [[]])

    # ---------- signalInfo / messageInfo (D8) ------------
    def add_info_field(structs, field, value_of):
        if not isinstance(structs, StructArray):
            return structs
        for d in structs.flat_column_major():
            d[field] = value_of(d)
        if field not in structs.fields:
            structs.fields = list(structs.fields) + [field]
        return structs

    def signal_info561(it, a):
        out = ORIG["signalInfo"](it, a)
        return add_info_field(out, "MultiplexorName",
                         lambda d: "")

    def message_info561(it, a):
        out = ORIG["messageInfo"](it, a)
        return add_info_field(
            out, "VFrameFormat",
            lambda d: "ExtendedCAN" if scalar_of(
                "messageInfo", d.get("Extended", 0),
                "Extended") else "StandardCAN")

    # ---------- registration -----------------------------
    S = {}

    def reg(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, arity):
        note = "\nگام ۵۶۱: نقص‌های D1-D8 گام ۵۵۸ رسیدگی شد " \
            "(ext_compat561)."
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = head.rstrip() + note \
                + "\nمثال:" + tail
        else:
            help_text = help_text + note
        S[name] = (fn, help_text, arity,
                   ORIG_CAT.get(name, cat))

    DBC_EX = (
        "f=fopen('ex561.dbc','w'); "
        "fprintf(f,'VERSION \"\"\\nBU_: ECU\\n"
        "BO_ 2566844416 PG1: 8 ECU\\n"
        " SG_ Speed : 0|16@1+ (0.5,0) [0|100] \"km/h\" ECU\\n'); "
        "fclose(f); db=canDatabase('ex561.dbc'); ")
    ASC_EX = (
        "f=fopen('ex561.asc','w'); "
        "fprintf(f,'0.100000 1 64 Rx d 8 2A F8 00 00 00 00 "
        "00 00\\n'); fclose(f); ")

    reg("transmitPeriodic", transmit_periodic,
        "transmitPeriodic(canch,msg,'On',period)\n"
        "ارسال دوره‌ای پیام روی کانال؛ period ثانیه و "
        "پیش‌فرض 0.5 است؛ 'Off' متوقف می‌کند.\n"
        "مثال: tx=canChannel('MathWorks','Virtual 1',1); "
        "m=canMessage(100,false,8); "
        "transmitPeriodic(tx,m,'On',0.5); "
        "transmitPeriodic(tx,m,'Off')", (3, 4))
    reg("transmitEvent", transmit_event,
        "transmitEvent(canch,msg,'On')\n"
        "با نوشتن Data یا Signals پیام ثبت‌شده، خودکار "
        "ارسال می‌شود؛ 'Off' خاموش می‌کند.\n"
        "مثال: tx=canChannel('MathWorks','Virtual 1',1); "
        "m=canMessage(100,false,8); "
        "transmitEvent(tx,m,'On'); "
        "transmitEvent(tx,m,'Off')", (3, 3))
    reg("transmitConfiguration", transmit_configuration,
        "transmitConfiguration(canch)\n"
        "پیکربندی ارسال دوره‌ای و رویدادی کانال را "
        "نمایش می‌دهد.\n"
        "مثال: tx=canChannel('MathWorks','Virtual 1',1); "
        "transmitConfiguration(tx)", (1, 1))
    reg("replay", replay561,
        "replay(canch,messages)\n"
        "پیام‌های ثبت‌شده را دوباره روی کانال می‌فرستد.\n"
        "مثال: tx=canChannel('MathWorks','Virtual 1',1); "
        "rx=canChannel('MathWorks','Virtual 1',2); "
        "start(rx); start(tx); "
        "replay(tx,canMessage(100,false,8)); receive(rx)",
        (2, 2))
    reg("discard", discard561,
        "discard(canch)\n"
        "صف دریافت کانال را خالی می‌کند.\n"
        "مثال: rx=canChannel('MathWorks','Virtual 1',2); "
        "start(rx); discard(rx)", (1, 1))
    reg("filterBlockOnly", filter_block_only,
        "filterBlockOnly(chan,pgname)\n"
        "فقط گروه‌های پارامتر نام‌بردهٔ J1939 را مسدود "
        "می‌کند.\n"
        "مثال: " + DBC_EX +
        "chan=j1939Channel(db,'MathWorks','Virtual 1',1); "
        "filterBlockOnly(chan,'PG1')", (2, 2))
    reg("j1939Channel", j1939_channel,
        "chan = j1939Channel(db,vendor,device,index)\n"
        "کانال J1939 روی دستگاه مجازی MathWorks با "
        "پایگاه دادهٔ DBC.\n"
        "مثال: " + DBC_EX +
        "chan=j1939Channel(db,'MathWorks','Virtual 1',1)",
        (3, 4))
    reg("j1939ParameterGroup", j1939_parameter_group,
        "pg = j1939ParameterGroup(db,pgname)\n"
        "گروه پارامتر J1939 از پایگاه داده با نام.\n"
        "مثال: " + DBC_EX + "pg=j1939ParameterGroup(db,'PG1')",
        (2, 2))
    reg("j1939ParameterGroupTimetable",
        j1939_pg_timetable,
        "tt = j1939ParameterGroupTimetable(msg)\n"
        "گروه‌های پارامتر J1939 را timetable می‌کند.\n"
        "مثال: " + DBC_EX +
        "tt=j1939ParameterGroupTimetable("
        "j1939ParameterGroup(db,'PG1'))", (1, 2))
    reg("j1939SignalTimetable", j1939_signal_timetable,
        "tt = j1939SignalTimetable(pgtt,pgnames)\n"
        "timetable سیگنال‌های گروه پارامتر J1939.\n"
        "مثال: " + DBC_EX +
        "tt=j1939SignalTimetable("
        "j1939ParameterGroupTimetable("
        "j1939ParameterGroup(db,'PG1')),'PG1')", (1, 2))
    reg("canMessageTimetable", message_timetable(
            "canMessageTimetable", "CAN"),
        "tt = canMessageTimetable(msg,database)\n"
        "پیام‌های CAN را timetable می‌کند؛ ستون‌ها Time و "
        "ID و Extended و Name و Data و Length و Signals و "
        "Error و Remote.\n"
        "مثال: tt=canMessageTimetable(canMessage(100,false,8))",
        (1, 2))
    reg("canFDMessageTimetable", message_timetable(
            "canFDMessageTimetable", "CAN FD"),
        "tt = canFDMessageTimetable(msg,database)\n"
        "پیام‌های CAN FD را timetable می‌کند.\n"
        "مثال: tt=canFDMessageTimetable("
        "canFDMessage(100,false,16))", (1, 2))
    reg("canSignalTimetable", can_signal_timetable,
        "tt = canSignalTimetable(msgtimetable,msgnames)\n"
        "timetable سیگنال هر پیام؛ بی‌نام ساختارِ "
        "timetableها برمی‌گردد.\n"
        "مثال: " + DBC_EX +
        "m=canMessage(2566844416-2147483648,true,8); "
        "attachDatabase(m,db); "
        "tt=canSignalTimetable(canMessageTimetable(m),'PG1')",
        (1, 2))
    reg("canMessageImport", can_message_import,
        "msgs = canMessageImport(file,format,database)\n"
        "واردکردن لاگ Vector ASC یا Kvaser TXT؛ گزینهٔ "
        "OutputFormat با 'timetable'.\n"
        "مثال: " + ASC_EX +
        "msgs=canMessageImport('ex561.asc','Vector')",
        (2, 6))
    reg("canSignalImport", can_signal_import,
        "sigs = canSignalImport(file,format,database)\n"
        "واردکردن لاگ و برگرداندن timetable سیگنال‌ها.\n"
        "مثال: " + DBC_EX + ASC_EX +
        "sigs=canSignalImport('ex561.asc','Vector',db)",
        (2, 6))
    reg("blfread", blf_read,
        "data = blfread(blfFile,chanID)\n"
        "خواندن لاگ BLF؛ بی‌شمارهٔ کانال cell array از "
        "timetableها. زیرمجموعهٔ این پیاده‌سازی.\n"
        "مثال: tt=canMessageTimetable(canMessage(100,false,8)); "
        "if exist('ex561.blf','file'), delete('ex561.blf'); end; "
        "blfwrite('ex561.blf',tt,1,'CAN'); "
        "data=blfread('ex561.blf',1)", (1, 8))
    reg("blfwrite", blf_write,
        "blfwrite(blfFile,data,chanID,prot)\n"
        "نوشتن timetable در فایل BLF تازه؛ فایل موجود "
        "بازنویسی نمی‌شود. زیرمجموعهٔ این پیاده‌سازی.\n"
        "مثال: tt=canMessageTimetable(canMessage(100,false,8)); "
        "if exist('ex561w.blf','file'), "
        "delete('ex561w.blf'); end; "
        "blfwrite('ex561w.blf',tt,1,'CAN')", (4, 4))
    reg("blfinfo", blf_info,
        "info = blfinfo(blfFile)\n"
        "اطلاعات فایل BLF: نام، شمار اشیا، زمان آغاز و "
        "پایان و فهرست کانال‌ها.\n"
        "مثال: tt=canMessageTimetable(canMessage(100,false,8)); "
        "if exist('ex561i.blf','file'), "
        "delete('ex561i.blf'); end; "
        "blfwrite('ex561i.blf',tt,1,'CAN'); "
        "info=blfinfo('ex561i.blf')", (1, 1))
    reg("arxmlDatabase", arxml_database,
        "db = arxmlDatabase(file.arxml)\n"
        "پایگاه دادهٔ CAN از فایل ARXML (فقط ISignalIPDU؛ "
        "زیرمجموعهٔ این پیاده‌سازی).\n"
        "مثال: f=fopen('ex561.arxml','w'); "
        "fprintf(f,'<AUTOSAR><CAN-FRAME><SHORT-NAME>Engine"
        "</SHORT-NAME><FRAME-LENGTH>8</FRAME-LENGTH>"
        "<CAN-IDENTIFIER>100</CAN-IDENTIFIER>"
        "<I-SIGNAL-TO-I-PDU-MAPPING><SHORT-NAME>Speed"
        "</SHORT-NAME><START-POSITION>0</START-POSITION>"
        "</I-SIGNAL-TO-I-PDU-MAPPING></CAN-FRAME>"
        "<I-SIGNAL><SHORT-NAME>Speed</SHORT-NAME>"
        "<LENGTH>16</LENGTH></I-SIGNAL></AUTOSAR>'); "
        "fclose(f); db=arxmlDatabase('ex561.arxml')", (1, 1))
    reg("linDatabase", lin_database,
        "db = linDatabase(file.ldf)\n"
        "پایگاه دادهٔ LIN از فایل LDF برای شناسایی و "
        "رمزگشایی؛ کانال LIN نیست.\n"
        "مثال: f=fopen('ex561.ldf','w'); "
        "fprintf(f,'Signals { Speed: 16, 0, ECU; }\\n"
        "Frames { Engine: 16, ECU, 8 { Speed, 0; } }'); "
        "fclose(f); db=linDatabase('ex561.ldf')", (1, 1))
    reg("linMessageTimetable", lin_message_timetable,
        "tt = linMessageTimetable(tt,linDb)\n"
        "رمزگشایی پیام‌های LIN timetable با پایگاه دادهٔ "
        "LDF.\n"
        "مثال: f=fopen('ex561.ldf','w'); "
        "fprintf(f,'Signals { Speed: 16, 0, ECU; }\\n"
        "Frames { Engine: 16, ECU, 8 { Speed, 0; } }'); "
        "fclose(f); db=linDatabase('ex561.ldf'); "
        "tt=linMessageTimetable("
        "canMessageTimetable(canMessage(16,false,8)),db)",
        (2, 2))

    override("canMessage", can_message561, (0, 6))
    override("canFDMessage", can_fd_message561, (0, 6))
    override("canChannel", can_channel561, (0, 4))
    override("canFDChannel", can_fd_channel561, (0, 4))
    override("start", start561, (1, 1))
    override("stop", stop561, (1, 1))
    override("transmit", transmit561, (2, 2))
    override("receive", receive561, (1, 6))
    override("pack", pack561, (5, 5))
    override("attachDatabase", attach_database561, (2, 2))
    override("filterAllowAll", filter561("filterAllowAll"),
             (1, 1))
    override("filterAllowOnly", filter561("filterAllowOnly"),
             (2, 3))
    override("filterBlockAll", filter561("filterBlockAll"),
             (1, 1))
    override("configBusSpeed", config_bus_speed561, (2, 4))
    override("extractAll", extract561("extractAll"), (2, 2))
    override("extractRecent", extract561("extractRecent"),
             (1, 2))
    override("extractTime", extract561("extractTime"), (3, 3))
    override("class", class561, (1, 1))
    override("isa", isa561, (2, 2))
    override("isobject", isobject561, (1, 1))
    override("fieldnames", fieldnames561, (1, 1))
    override("properties", properties561, (1, 1))
    override("disp", disp561, (1, 1))
    override("copy", copy561, (1, 1))
    override("get", get561, (1, 2))
    override("signalInfo", signal_info561, (2, 3))
    override("messageInfo", message_info561, (2, 3))
    return S
