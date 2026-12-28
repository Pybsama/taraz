# -*- coding: utf-8 -*-
"""گام ۶۹۳ — سازگاری Data Acquisition Toolbox: نقص‌های
D1 تا D8 گام ۶۹۰ (fuzz690-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz690 و ext_compat689؛ mr.py
دست نخورد. هر override درون هستهٔ ۶۹۰ را از closure
می‌خواند تا سبد فازینگ ۶۹۰ صفر بماند. قراردادها از
صفحات رسمی MathWorks: read(d) یک اسکن و read(d,span)
span اسکن/مدت/'all' و خروجی پیش‌فرض timetable با ستون
Time و متغیر Device_channel و OutputFormat='Matrix'
ماتریس و [data,timestamps,triggerTime] و readwrite
پیش‌فرض timetable و M>1
(https://www.mathworks.com/help/daq/daq.interfaces.dataacquisition.read.html
و https://es.mathworks.com/help/daq/daq.interfaces.dataacquisition.readwrite.html)؛
daqlist جدول VendorID/DeviceID/Description/Model/
DeviceInfo و با فروشنده DeviceID/Description/Model/
DeviceInfo و daqvendorlist جدول ID/FullName/
AdaptorVersion/DriverVersion
(https://UK.mathworks.com/help/releases/R2022b/daq/troubleshooting-tips.html)؛
ویژگی‌های DataAcquisition: Rate و Running و
NumScansAvailable و NumScansAcquired و NumScansQueued و
NumScansOutputByHardware و RateLimit و ScansAvailableFcn
و ScansAvailableFcnCount و ScansRequiredFcn و
ErrorOccurredFcn و DigitalTriggerTimeout و UserData و
start(d,'Continuous') و callback با (src,evt) و خواندن
درون callback و stop از درون callback
(https://www.mathworks.com/help/daq/acquire-data-from-same-device-at-different-rates.html)؛
کانال Range پیش‌فرض ‎-10 تا +10 ولت و Coupling و
TerminalConfig و Name به صورت Dev1_ai1 و get/set
(https://se.mathworks.com/help/daq/channel-properties.html)؛
resetcounters شمارنده را بازنشانی می‌کند
(https://au.mathworks.com/help/daq/acquire-counter-input-data.html)؛
daqhelp و daqsupport در فهرست توابع کشف سخت‌افزارند.
هر جا حدس است برچسب خورده.

D1 نیمه‌بسته: انتساب ویژگی با قلاب
_HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV حفظ شد)
اعتبارسنجی و به رجیستری همگام می‌شود و عکس تازه
برمی‌گردد؛ ویژگی خواندنی‌تنها خطا می‌دهد. get و set
مقدار زنده می‌دهند و class و isa و isvalid و properties
و methods و fieldnames و isobject روی شیء DAQ و کانال
کار می‌کنند و رجیستری مرجع است (عکس کهنه Rate را
برنمی‌گرداند). خواندن مستقیم d.NumScansAcquired همچنان
عکس لحظه‌ای است و سنجاق است، چون قلاب خواندن فیلد در
موتور نیست.
D2 نیمه‌بسته: read و write و start و stop و flush روی
شیء DAQ dispatch می‌شوند و روی ورودی دیگر معنای پیشین
را دارند. read span عددی/مدت/'all' و OutputFormat و
چندخروجی دارد؛ write خروجی را با سنجش بازه می‌نویسد؛
start پس‌زمینه (محدود/Continuous/RepeatOutput) و stop
و flush بافر را مدیریت می‌کنند.
D3 نیمه‌بسته: سخت‌افزار واقعی نیست و هیچ ادعای ساختگی
نمی‌شود: میدان Transport='simulated-analytic' در هر عکس
آن را آشکار می‌گوید و daqlist فقط دستگاه شبیه‌سازی‌شدهٔ
Dev1 هر فروشنده را با Description آشکار
'Simulated device (no hardware)' می‌آورد. فهرست
سخت‌افزار واقعی سیستم سنجاق است.
D4 نیمه‌بسته: read timetable با Time و متغیر
Device_channel می‌دهد و daqlist و daqvendorlist جدول
با ستون‌های مستندند (مقدار نسخه تهی، عدد ساخته
نمی‌شود) و Channels ساختار کانال‌هاست. getscandata و
inputSingleScan و readwrite پیش‌فرض ماتریس ماندند چون
سبد فازینگ ۶۹۰ همان را می‌سنجد (readwrite با
OutputFormat='Timetable' جدول زمانی می‌دهد) و خروجی
عددی preload و مانند آن و سلولی daqchannellist سنجاق
است.
D5 نیمه‌بسته: ScansAvailableFcn واقعاً صدا زده می‌شود:
start محدود اسکن‌ها را در بافر می‌نشاند و به‌ازای هر
ScansAvailableFcnCount یک بار callback با (src,evt)
(دستهٔ تابع یا نام تابع) اجرا می‌شود و callback می‌تواند
read و stop کند؛ start Continuous یک دسته تولید می‌کند
و هر read تخلیه‌کننده دستهٔ بعد را می‌سازد تا stop.
ScansRequiredFcn هنگام نیاز خروجی در RepeatOutput صدا
زده می‌شود و ErrorOccurredFcn خطای callback را
می‌گیرد. تولید هم‌زمان و قطعی است نه نخ واقعی؛
زمان‌بندی دیواری سنجاق است.
D6 نیمه‌بسته: daqhelp و daqsupport و resetcounters و
startForeground افزوده شد و فروشنده‌های audio و
directsound با کانال Audio پذیرفته می‌شوند و
addtrigger/addclock ثبت و در get دیده می‌شوند.
daq.createSession نقطه‌دار و بلوک Simulink سنجاق است و
تریگر/کلاک بر اکتساب اثر ندارند.
D7 نیمه‌بسته: بازهٔ کانال سنجیده می‌شود (Voltage
‎[-10 10] و Current ‎[-0.1 0.1] و Thermocouple
‎[-210 1200] و دیجیتال ۰/۱؛ بقیه حدس برچسب‌خورده) و
ch.Range با انتساب عوض می‌شود و خروجی بیرون بازه خطاست
و NumScansAvailable اسکن ورودی آمادهٔ بافر است و
NumScansQueued طول صف خروجی و flush هر دو را خالی
می‌کند و RateLimit تهی است (نامعلوم، ساخته نمی‌شود) و
Rate فقط مثبت سنجیده می‌شود. کران واقعی Rate سخت‌افزار
سنجاق است.
D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد و
tombstone می‌گذارد و isvalid پس از آن نادرست است و
daqreset همه را tombstone و پاک می‌کند و رویداد
callback هست. متد نقطه‌ای d.read مرز موتور ماند و
سنجاق است.
"""
import math
import re
import time


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    DurationArray = H["DurationArray"]
    multi_out = H["multi_out"]
    ORIG = dict(_mr.BUILTINS)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    CAT = "Data Acquisition Toolbox"
    S = {}

    # ---- core internals of step 690, read from closures ----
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

    for _n in ("daq daqlist addinput addoutput readwrite "
               "preload getscandata inputSingleScan "
               "outputSingleScan startBackground trigger "
               "removechannel addtrigger").split():
        _collect(ORIG[_n])

    REG = CORE["REG"]
    core_obj = CORE["obj"]
    new_state = CORE["new_state"]
    inputs = CORE["inputs"]
    outputs = CORE["outputs"]
    sample = CORE["sample"]
    acquire = CORE["acquire"]
    check_out = CORE["check_out"]
    matrix = CORE["matrix"]
    scan_count = CORE["scan_count"]
    add_channel = CORE["add_channel"]
    VENDORS = CORE["VENDORS"]

    OV = {}       # DaqId -> overlay dict (D1/D5/D7)
    TOMB = {}     # DaqId -> snapshot dict of deleted (D8)
    LAST_IT = [None]
    EXTRA_VENDORS = ("audio", "directsound")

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

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    # ---------- identity / overlay / snapshot (D1/D3) ----
    def daq_id(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if "DaqId" not in d or "DaqClass" not in d:
            return None
        try:
            return int(np.asarray(d["DaqId"], dtype=float)
                       .ravel()[0])
        except Exception:
            return None

    def is_daq(v):
        iid = daq_id(v)
        return iid is not None and (iid in REG or iid in TOMB)

    def chan_ref(v):
        """(daq_id, index0) for a channel struct, else None."""
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if "DaqId" not in d or "ID" not in d \
                or "Index" not in d or "DaqClass" in d:
            return None
        try:
            iid = int(np.asarray(d["DaqId"], dtype=float)
                      .ravel()[0])
            idx = int(np.asarray(d["Index"], dtype=float)
                      .ravel()[0]) - 1
        except Exception:
            return None
        if iid not in REG:
            return None
        if not 0 <= idx < len(REG[iid]["channels"]):
            return None
        return iid, idx

    def ov(st):
        return OV.setdefault(st["id"], {
            "buffer": [],        # (scan_index, row list)
            "origin": None,      # scan index at t=0
            "avail_fcn": None,
            # default count: guess from documented Rate/10
            # guidance, labelled in compat693-fa.md
            "avail_count": None,
            "req_fcn": None, "req_count": None,
            "err_fcn": None,
            # default 10 s: guess, labelled
            "trig_timeout": 10.0,
            "user_data": np.zeros((0, 0)),
            "cb_count": 0, "cb_error": "", "cb_pending": 0,
            "ranges": {},        # channel index -> [lo, hi]
            "coupling": {}, "termcfg": {},
            "mode": None,        # None|finite|continuous|repeat
            "firing": False,
        })

    def avail_count(st):
        o = ov(st)
        if o["avail_count"] is None:
            return max(1, int(round(st["rate"] / 10.0)))
        return o["avail_count"]

    def req_count(st):
        o = ov(st)
        if o["req_count"] is None:
            return avail_count(st)
        return o["req_count"]

    # default channel ranges; Voltage/Current/Thermocouple
    # documented, the rest labelled guesses
    DEF_RANGE = {"Voltage": (-10.0, 10.0),
                 "Current": (-0.1, 0.1),
                 "Thermocouple": (-210.0, 1200.0),
                 "RTD": (-200.0, 850.0),
                 "Digital": (0.0, 1.0),
                 "Audio": (-1.0, 1.0),
                 "Counter": (0.0, float("inf"))}

    def chan_range(st, c):
        o = ov(st)
        if c["index"] in o["ranges"]:
            return list(o["ranges"][c["index"]])
        lo, hi = DEF_RANGE.get(c["meas"], (-10.0, 10.0))
        return [lo, hi]

    def chan_name(c):
        return re.sub(r"[^A-Za-z0-9_]", "_",
                      f"{c['device']}_{c['chan']}")

    def chan_snapshot(st, c):
        o = ov(st)
        f = {"DaqId": one(st["id"]), "Device": c["device"],
             "ID": c["chan"], "MeasurementType": c["meas"],
             "Direction": c["dir"],
             "Index": one(c["index"] + 1),
             "Name": chan_name(c),
             "Range": np.array([chan_range(st, c)],
                               dtype=float),
             "Coupling": o["coupling"].get(c["index"], "DC"),
             "TerminalConfig": o["termcfg"].get(
                 c["index"], "Differential")}
        return StructArray(list(f), [[f]])

    def channels_struct(st):
        if not st["channels"]:
            return StructArray(["Index", "ID"], [[]])
        rows = [chan_snapshot(st, c).data[0][0]
                for c in st["channels"]]
        return StructArray(list(rows[0]), [rows])

    def snapshot(st):
        out = core_obj(st)
        d = out.data[0][0]
        o = ov(st)
        extra = {
            # D7: available = buffered input scans ready
            "NumScansAvailable": one(len(o["buffer"])),
            "NumScansQueued": one(len(st["queue"])),
            # D7: unknown hardware limit, never invented
            "RateLimit": np.zeros((0, 0)),
            "ScansAvailableFcn": o["avail_fcn"]
            if o["avail_fcn"] is not None else "",
            "ScansAvailableFcnCount": one(avail_count(st)),
            "ScansRequiredFcn": o["req_fcn"]
            if o["req_fcn"] is not None else "",
            "ScansRequiredFcnCount": one(req_count(st)),
            "ErrorOccurredFcn": o["err_fcn"]
            if o["err_fcn"] is not None else "",
            "DigitalTriggerTimeout": one(o["trig_timeout"]),
            "UserData": o["user_data"],
            "Channels": channels_struct(st),
            "CallbackCount": one(o["cb_count"]),
            "LastCallbackError": o["cb_error"],
            # D3: honest transport, no faked hardware
            "Transport": "simulated-analytic",
        }
        for k, v in extra.items():
            if k not in out.fields:
                out.fields.append(k)
            d[k] = v
        return out

    def st_of(name, v):
        iid = daq_id(v)
        if iid is None:
            err(name, "شیء DataAcquisition لازم است")
        if iid in TOMB:
            err(name, "شیء DataAcquisition حذف شده است (D8)")
        if iid not in REG:
            err(name, "شیء DataAcquisition ناشناخته است")
        # registry is authoritative; a stale snapshot copy
        # never reverts Rate (D1)
        return REG[iid]

    # ---------- property write sync (D1/D7) ----------
    READ_ONLY = {
        "DaqId", "DaqClass", "Vendor", "Running",
        "NumScansAcquired", "NumScansAvailable",
        "NumScansQueued", "NumScansOutputByHardware",
        "NumChannels", "NumInputChannels",
        "NumOutputChannels", "RateLimit", "Channels",
        "CallbackCount", "LastCallbackError", "Transport",
    }

    def set_fcn(name, o, key, v):
        if is_handle(v):
            o[key] = v
        else:
            t = text(name, v).strip()
            o[key] = t if t else None

    def set_property(name, st, prop, v):
        o = ov(st)
        if prop in READ_ONLY:
            err(name, f"ویژگی {prop} خواندنی‌تنهاست (D1)")
        if prop == "Rate":
            r = num(name, v)
            if r <= 0:
                err(name, "Rate مثبت است")
            st["rate"] = r
        elif prop == "ScansAvailableFcn":
            set_fcn(name, o, "avail_fcn", v)
        elif prop == "ScansRequiredFcn":
            set_fcn(name, o, "req_fcn", v)
        elif prop == "ErrorOccurredFcn":
            set_fcn(name, o, "err_fcn", v)
        elif prop in ("ScansAvailableFcnCount",
                      "ScansRequiredFcnCount"):
            n = num(name, v)
            if n < 1 or n != int(n):
                err(name, f"{prop} صحیح مثبت است")
            o["avail_count" if "Available" in prop
              else "req_count"] = int(n)
        elif prop == "DigitalTriggerTimeout":
            t = num(name, v)
            if t < 0:
                err(name, "DigitalTriggerTimeout نامنفی است")
            o["trig_timeout"] = t
        elif prop == "UserData":
            o["user_data"] = v
        else:
            err(name, f"ویژگی ناشناخته {prop} (D1)")

    def set_chan_property(name, st, idx, prop, v):
        o = ov(st)
        c = st["channels"][idx]
        if prop == "Range":
            a = np.asarray(as_array(v), dtype=float).ravel()
            if a.size != 2 or a[0] >= a[1]:
                err(name, "Range بردار [min max] با min<max "
                          "است (D7)")
            o["ranges"][idx] = [float(a[0]), float(a[1])]
        elif prop == "Coupling":
            t = text(name, v).strip().upper()
            if t not in ("AC", "DC"):
                err(name, "Coupling برابر AC یا DC است")
            o["coupling"][idx] = t
        elif prop == "TerminalConfig":
            t = text(name, v).strip()
            if t not in ("Differential", "SingleEnded",
                         "SingleEndedNonReferenced",
                         "PseudoDifferential"):
                err(name, "TerminalConfig ناشناخته است")
            o["termcfg"][idx] = t
        elif prop in ("ID", "Device", "MeasurementType",
                      "Direction", "Index", "Name", "DaqId"):
            err(name, f"ویژگی کانال {prop} خواندنی‌تنهاست "
                      "(D1)")
        else:
            err(name, f"ویژگی کانال ناشناخته {prop} (D1)")
        return chan_snapshot(st, c)

    def assign_hook(value, prop, val):
        iid = daq_id(value)
        if iid is not None and iid in REG:
            st = REG[iid]
            set_property("set", st, prop, val)
            return snapshot(st)
        ref = chan_ref(value)
        if ref is not None:
            st = REG[ref[0]]
            return set_chan_property("set", st, ref[1],
                                     prop, val)
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- range validation (D7) ----------
    def check_range(name, st, data):
        check_out(name, st, data)
        for j, c in enumerate(outputs(st)):
            lo, hi = chan_range(st, c)
            col = data[:, j]
            if np.any(col < lo) or np.any(col > hi):
                err(name, f"خروجی کانال {c['chan']} بیرون "
                          f"بازهٔ [{lo:g} {hi:g}] است (D7)")
        return data

    def out_matrix(name, v):
        return matrix(name, v)

    # ---------- background production + callback (D5) ----
    def produce(it, st, n):
        """Generate n analytic scans into the buffer."""
        ins = inputs(st)
        if not ins:
            err("start", "کانال ورودی نیست")
        o = ov(st)
        if o["origin"] is None:
            o["origin"] = st["scan"]
        for i in range(n):
            idx = st["scan"] + i
            row = [sample(st, j, c["meas"], idx)
                   for j, c in enumerate(ins)]
            o["buffer"].append((idx, row))
        st["scan"] += n
        st["acquired"] += n
        ov(st)["cb_pending"] += n
        maybe_fire(it, st)

    def call_fcn(it, st, fcn, event):
        runner = it if it is not None else LAST_IT[0]
        if runner is None:
            raise EvalError("callback: مفسر نیست")
        if is_handle(fcn):
            runner.call_handle(fcn, [snapshot(st), event], 0)
        elif isinstance(fcn, str) and fcn:
            runner.call_named(fcn, [snapshot(st), event], 0)

    def maybe_fire(it, st):
        o = ov(st)
        if o["firing"] or o["avail_fcn"] is None:
            return
        while o["cb_pending"] >= avail_count(st) \
                and o["avail_fcn"] is not None:
            o["cb_pending"] -= avail_count(st)
            o["cb_count"] += 1
            event = StructArray(
                ["Type", "NumScansAvailable"],
                [[{"Type": "ScansAvailable",
                   "NumScansAvailable":
                   one(len(o["buffer"]))}]])
            o["firing"] = True
            try:
                call_fcn(it, st, o["avail_fcn"], event)
            except Exception as exc:  # recorded, never hidden
                o["cb_error"] = str(exc)
                if o["err_fcn"] is not None:
                    ev2 = StructArray(
                        ["Type", "Error"],
                        [[{"Type": "ErrorOccurred",
                           "Error": str(exc)}]])
                    try:
                        call_fcn(it, st, o["err_fcn"], ev2)
                    except Exception as exc2:
                        o["cb_error"] += f"; {exc2}"
                break
            finally:
                o["firing"] = False
            if not st["running"] and o["mode"] != "finite":
                break

    def fire_required(it, st):
        o = ov(st)
        if o["req_fcn"] is None or o["firing"]:
            return
        o["cb_count"] += 1
        event = StructArray(
            ["Type", "NumScansRequired"],
            [[{"Type": "ScansRequired",
               "NumScansRequired": one(req_count(st))}]])
        o["firing"] = True
        try:
            call_fcn(it, st, o["req_fcn"], event)
        except Exception as exc:
            o["cb_error"] = str(exc)
        finally:
            o["firing"] = False

    # ---------- timetable construction (D4) ----------
    def timetable(it, st, rows, scan_idx, origin):
        ins = inputs(st)
        names = [chan_name(c) for c in ins]
        times = np.array(
            [[(i - origin) / st["rate"]] for i in scan_idx],
            dtype=float) if scan_idx else np.zeros((0, 1))
        dur = DurationArray(times / 86400.0)
        dur.unit = "s"
        cols = []
        data = np.array(rows, dtype=float) if rows else \
            np.zeros((0, len(ins)))
        for j in range(len(ins)):
            cols.append(data[:, [j]])
        args = [dur] + cols + ["VariableNames",
                               CellArray([names])]
        return ORIG["timetable"](it, args)

    def parse_output_format(name, args):
        """Split positional args from OutputFormat pair."""
        pos, fmt, i = [], "timetable", 0
        while i < len(args):
            t = text_of(args[i])
            if t is not None and t.strip().lower() == \
                    "outputformat":
                if i + 1 >= len(args):
                    err(name, "OutputFormat مقدار می‌خواهد")
                fmt = text(name, args[i + 1]).strip().lower()
                if fmt not in ("timetable", "matrix"):
                    err(name, "OutputFormat برابر Timetable "
                              "یا Matrix است")
                i += 2
            else:
                pos.append(args[i])
                i += 1
        return pos, fmt

    def duration_seconds(v):
        if isinstance(v, DurationArray):
            return float(np.asarray(v.data, dtype=float)
                         .ravel()[0]) * 86400.0
        return None

    def trigger_time(it):
        return ORIG["datetime"](it, ["now"])

    # ---------- constructors / discovery (D3/D4/D6) ------
    def vendor_of(name, v):
        t = text(name, v).strip().lower()
        if t not in VENDORS + EXTRA_VENDORS:
            err(name, "vendor باید "
                      + " یا ".join(VENDORS + EXTRA_VENDORS)
                      + " باشد")
        return t

    def b_daq(it, a):
        if len(a) > 1:
            err("daq", "daq([vendor]) است")
        vend = vendor_of("daq", a[0]) if a else "ni"
        return snapshot(new_state(vend))

    FULL_NAMES = {"ni": "National Instruments",
                  "mcc": "Measurement Computing",
                  "digilent": "Digilent Inc.",
                  "audio": "Audio",
                  "directsound": "DirectSound"}

    def b_daqlist(it, a):
        vend = vendor_of("daqlist", a[0]) if a else None
        rows = [v for v in VENDORS
                if vend is None or v == vend]
        # D3: simulated Dev1 only, labelled as such
        desc = CellArray(
            [["Simulated device (no hardware)"]
             for _ in rows])
        model = CellArray([["Simulated"] for _ in rows])
        info = CellArray(
            [[f"{v}:Dev1 (simulated)"] for v in rows])
        dev = CellArray([["Dev1"] for _ in rows])
        if vend is None:
            names = ["VendorID", "DeviceID", "Description",
                     "Model", "DeviceInfo"]
            cols = [CellArray([[v] for v in rows]), dev,
                    desc, model, info]
        else:
            names = ["DeviceID", "Description", "Model",
                     "DeviceInfo"]
            cols = [dev, desc, model, info]
        return TableArray(names, cols)

    def b_daqvendorlist(it, a):
        rows = list(VENDORS)
        names = ["ID", "FullName", "AdaptorVersion",
                 "DriverVersion"]
        cols = [CellArray([[v] for v in rows]),
                CellArray([[FULL_NAMES[v]] for v in rows]),
                # versions unknown: empty, never invented
                CellArray([[""] for _ in rows]),
                CellArray([[""] for _ in rows])]
        return TableArray(names, cols)

    def delete_one(st):
        st["running"] = 0
        snap = snapshot(st)
        TOMB[st["id"]] = snap.data[0][0]
        REG.pop(st["id"], None)
        OV.pop(st["id"], None)

    def b_daqreset(it, a):
        n = len(REG)
        for st in list(REG.values()):
            delete_one(st)
        return one(n)

    def b_daqhelp(it, a):
        return ("Data Acquisition Toolbox: daq, addinput, "
                "addoutput, read, write, readwrite, start, "
                "stop, flush, preload, daqlist, "
                "daqvendorlist, daqreset")

    def b_daqsupport(it, a):
        vend = vendor_of("daqsupport", a[0]) if a else None
        rows = [v for v in VENDORS + EXTRA_VENDORS
                if vend is None or v == vend]
        return CellArray([[v] for v in rows])

    # ---------- channels (D1/D7) ----------
    def adder(direction):
        name = {"input": "addinput", "output": "addoutput",
                "bidirectional": "addbidirectional"}[direction]

        def fn(it, a):
            if len(a) != 4:
                err(name, f"{name}(d,device,channel,type) "
                          "است")
            st = st_of(name, a[0])
            meas = text(name, a[3])
            if direction == "bidirectional" and \
                    meas.lower() != "digital":
                err(name, "addbidirectional دیجیتال است")
            add_channel(name, st, a[1], a[2], meas, direction)
            return chan_snapshot(st, st["channels"][-1])
        return fn

    def legacy_adder(name, meas, direction):
        def fn(it, a):
            if len(a) != 3:
                err(name, f"{name}(d,device,channel) است")
            st = st_of(name, a[0])
            add_channel(name, st, a[1], a[2], meas, direction)
            return chan_snapshot(st, st["channels"][-1])
        return fn

    def b_removechannel(it, a):
        name = "removechannel"
        if len(a) != 2:
            err(name, "removechannel(d,index) است")
        st = st_of(name, a[0])
        ref = chan_ref(a[1])
        if ref is not None and ref[0] == st["id"]:
            idx = ref[1]
        elif isinstance(a[1], StructArray):
            d = a[1].data[0][0]
            idx = int(np.asarray(d["Index"], dtype=float)
                      .ravel()[0]) - 1
        else:
            idx = int(num(name, a[1])) - 1
        if not 0 <= idx < len(st["channels"]):
            err(name, "شاخص کانال بیرون بازه است")
        del st["channels"][idx]
        for i, c in enumerate(st["channels"]):
            c["index"] = i
        return snapshot(st)

    def connection(kind):
        name = "addtrigger" if kind == "triggers" \
            else "addclock"

        def fn(it, a):
            if len(a) != 5:
                err(name, f"{name}(d,type,role,source,"
                          "destination) است")
            st = st_of(name, a[0])
            typ = text(name, a[1]).strip()
            if typ.lower() not in ("digital", "analog"):
                err(name, "type باید Digital یا Analog باشد")
            role = text(name, a[2]).strip()
            src = text(name, a[3]).strip()
            dst = text(name, a[4]).strip()
            if not role or not src or not dst:
                err(name, "role/source/destination تهی نمی‌شود")
            st[kind].append((typ, role, src, dst))
            return one(len(st[kind]))
        return fn

    # ---------- read / write / start / stop / flush (D2) -
    def read_scans(it, st, span):
        """Return (rows, scan_idx, origin) for span."""
        o = ov(st)
        if span == "all":
            n = len(o["buffer"])
            if n == 0 and st["running"]:
                produce(it, st, avail_count(st))
                n = len(o["buffer"])
        else:
            n = span
            while len(o["buffer"]) < n and st["running"] \
                    and o["mode"] == "continuous":
                before = len(o["buffer"])
                produce(it, st, avail_count(st))
                if len(o["buffer"]) == before:
                    break
        take = min(n, len(o["buffer"]))
        origin = o["origin"] if o["origin"] is not None \
            else st["scan"]
        rows, idx = [], []
        for _ in range(take):
            i, row = o["buffer"].pop(0)
            idx.append(i)
            rows.append(row)
        if take < n:
            # foreground remainder, timestamps continue
            if not o["buffer"]:
                o["origin"] = None
            start_idx = st["scan"]
            data = acquire(st, n - take)
            for k in range(n - take):
                idx.append(start_idx + k)
                rows.append([float(x) for x in data[k]])
            if take == 0:
                origin = start_idx
        if not o["buffer"] and not st["running"]:
            o["origin"] = None
        return rows, idx, origin

    def b_read(it, a):
        if not a or not is_daq(a[0]):
            return ORIG["read"](it, a)
        name = "read"
        LAST_IT[0] = it
        st = st_of(name, a[0])
        pos, fmt = parse_output_format(name, list(a[1:]))
        if len(pos) > 1:
            err(name, "read(d[,span][,OutputFormat=...]) است")
        if not pos:
            span = 1
        else:
            secs = duration_seconds(pos[0])
            t = text_of(pos[0])
            if secs is not None:
                if secs <= 0:
                    err(name, "مدت خواندن مثبت است")
                span = max(1, int(round(secs * st["rate"])))
            elif t is not None:
                if t.strip().lower() != "all":
                    err(name, "span عدد یا مدت یا 'all' است")
                span = "all"
            else:
                span = scan_count(name, pos[0])
        rows, idx, origin = read_scans(it, st, span)
        data = np.array(rows, dtype=float) if rows else \
            np.zeros((0, len(inputs(st))))
        if fmt == "matrix":
            stamps = np.array(
                [[(i - origin) / st["rate"]] for i in idx],
                dtype=float) if idx else np.zeros((0, 1))
            return multi_out(it, [data, stamps,
                                  trigger_time(it)])
        return multi_out(it, [timetable(it, st, rows, idx,
                                        origin),
                              trigger_time(it)])

    def b_write(it, a):
        if not a or not is_daq(a[0]):
            return ORIG["write"](it, a)
        name = "write"
        LAST_IT[0] = it
        st = st_of(name, a[0])
        if len(a) != 2:
            err(name, "write(d,data) است")
        data = check_range(name, st, out_matrix(name, a[1]))
        st["queue"].extend(data.tolist())
        # foreground/repeat generation drains the queue (D7)
        drained = len(st["queue"])
        st["queue"] = []
        st["output"] += drained
        st["last_out"] = data.copy()
        return one(data.shape[0])

    def start_impl(it, st, mode_arg):
        o = ov(st)
        if st["running"]:
            err("start", "از پیش در حال اجراست")
        if mode_arg is None:
            mode, n = "continuous", None  # guess, labelled
        else:
            secs = duration_seconds(mode_arg)
            t = text_of(mode_arg)
            if secs is not None:
                if secs <= 0:
                    err("start", "مدت اجرا مثبت است")
                mode = "finite"
                n = max(1, int(round(secs * st["rate"])))
            elif t is not None:
                m = t.strip().lower()
                if m == "continuous":
                    mode, n = "continuous", None
                elif m in ("repeatoutput", "repeat"):
                    mode, n = "repeat", None
                else:
                    err("start", "حالت Continuous یا "
                                 "RepeatOutput یا مدت یا شمار "
                                 "اسکن است")
            else:
                mode = "finite"
                n = scan_count("start", mode_arg)
        o["mode"] = mode
        if mode == "finite":
            st["running"] = 1
            try:
                produce(it, st, n)
            finally:
                st["running"] = 0
            return one(n)
        st["running"] = 1
        if mode == "continuous":
            produce(it, st, avail_count(st))
            return one(avail_count(st))
        # repeat output: drain queue, ask for more (D5)
        drained = len(st["queue"])
        st["queue"] = []
        st["output"] += drained
        fire_required(it, st)
        if st["queue"]:
            st["output"] += len(st["queue"])
            st["queue"] = []
        return one(drained)

    def b_start(it, a):
        if not a or not is_daq(a[0]):
            return ORIG["start"](it, a)
        LAST_IT[0] = it
        st = st_of("start", a[0])
        if len(a) > 2:
            err("start", "start(d[,mode]) است")
        return start_impl(it, st, a[1] if len(a) == 2
                          else None)

    def b_stop(it, a):
        if not a or not is_daq(a[0]):
            return ORIG["stop"](it, a)
        st = st_of("stop", a[0])
        was = st["running"]
        st["running"] = 0
        ov(st)["mode"] = None
        return one(was)

    def b_flush(it, a):
        if not a or not is_daq(a[0]):
            return ORIG["flush"](it, a)
        st = st_of("flush", a[0])
        o = ov(st)
        n = len(o["buffer"]) + len(st["queue"])
        o["buffer"] = []
        o["origin"] = None
        st["queue"] = []
        return one(n)

    def b_start_background(it, a):
        name = "startBackground"
        if not 1 <= len(a) <= 2:
            err(name, "startBackground(d[,numScans]) است")
        LAST_IT[0] = it
        st = st_of(name, a[0])
        return start_impl(it, st, a[1] if len(a) == 2
                          else None)

    def b_start_foreground(it, a):
        name = "startForeground"
        if len(a) != 2:
            err(name, "startForeground(d,numScans) است")
        st = st_of(name, a[0])
        n = scan_count(name, a[1])
        acquire(st, n)
        return one(n)

    def b_trigger(it, a):
        if len(a) != 1:
            err("trigger", "trigger(d) است")
        st = st_of("trigger", a[0])
        if not st["running"]:
            err("trigger", "اجرا در جریان نیست")
        return one(1)

    def b_resetcounters(it, a):
        if len(a) != 1 or not is_daq(a[0]):
            err("resetcounters", "resetcounters(d) است")
        st = st_of("resetcounters", a[0])
        # counter channels read i*(j+1) from the scan
        # counter; resetting re-bases it (D6)
        st["scan"] = 0
        ov(st)["origin"] = None
        return one(1)

    # ---------- legacy acquisition with range check ------
    def b_getscandata(it, a):
        if len(a) != 2:
            err("getscandata", "getscandata(d,numScans) است")
        st = st_of("getscandata", a[0])
        return acquire(st, scan_count("getscandata", a[1]))

    def b_input_single(it, a):
        if len(a) != 1:
            err("inputSingleScan", "inputSingleScan(d) است")
        return acquire(st_of("inputSingleScan", a[0]), 1)

    def b_output_single(it, a):
        name = "outputSingleScan"
        if len(a) != 2:
            err(name, "outputSingleScan(d,data) است")
        st = st_of(name, a[0])
        data = check_range(name, st, out_matrix(name, a[1]))
        if data.shape[0] != 1:
            err(name, "outputSingleScan یک اسکن است")
        st["last_out"] = data.copy()
        st["output"] += 1
        return one(1)

    def queue_impl(name, st, data):
        check_range(name, st, data)
        st["queue"].extend(data.tolist())
        return one(len(st["queue"]))

    def b_preload(it, a):
        if len(a) != 2:
            err("preload", "preload(d,data) است")
        st = st_of("preload", a[0])
        return queue_impl("preload", st,
                          out_matrix("preload", a[1]))

    def b_queue_output(it, a):
        name = "queueOutputData"
        if len(a) != 2:
            err(name, "queueOutputData(d,data) است")
        st = st_of(name, a[0])
        return queue_impl(name, st, out_matrix(name, a[1]))

    def b_readwrite(it, a):
        name = "readwrite"
        if not a or not is_daq(a[0]):
            err(name, "readwrite(d,data) است")
        LAST_IT[0] = it
        st = st_of(name, a[0])
        pos, fmt = parse_output_format(name, list(a[1:]))
        # default stays matrix: fuzz690 basket pins it (D4)
        if len(pos) != 1:
            err(name, "readwrite(d,data) است")
        data = check_range(name, st, out_matrix(name, pos[0]))
        ins = inputs(st)
        if not ins:
            err(name, "کانال ورودی نیست")
        n = data.shape[0]
        rows = [[float(data[i, j % data.shape[1]])
                 for j in range(len(ins))]
                for i in range(n)]
        origin = st["scan"]
        idx = list(range(origin, origin + n))
        st["scan"] += n
        st["acquired"] += n
        st["output"] += n
        st["last_out"] = data.copy()
        arr = np.array(rows, dtype=float)
        if fmt == "timetable" and len(a) > 2:
            return multi_out(
                it, [timetable(it, st, rows, idx, origin),
                     trigger_time(it)])
        stamps = np.array([[i / st["rate"]]
                           for i in range(n)], dtype=float)
        return multi_out(it, [arr, stamps, trigger_time(it)])

    # ---------- generic protocol (D1/D8) ----------
    def b_get(it, a):
        if a and is_daq(a[0]):
            st = st_of("get", a[0])
            snap = snapshot(st)
            if len(a) == 1:
                return snap
            d = snap.data[0][0]
            if isinstance(a[1], CellArray):
                names = [x for r in a[1].data for x in r]
                vals = []
                for nm in names:
                    if nm not in d:
                        err("get", f"ویژگی ناشناخته {nm} (D1)")
                    vals.append(d[nm])
                return CellArray([vals])
            prop = text("get", a[1]).strip()
            if prop not in d:
                err("get", f"ویژگی ناشناخته {prop} (D1)")
            return d[prop]
        ref = chan_ref(a[0]) if a else None
        if ref is not None:
            st = REG[ref[0]]
            snap = chan_snapshot(st, st["channels"][ref[1]])
            if len(a) == 1:
                return snap
            d = snap.data[0][0]
            prop = text("get", a[1]).strip()
            if prop not in d:
                err("get", f"ویژگی کانال ناشناخته {prop} (D1)")
            return d[prop]
        return ORIG["get"](it, a)

    def b_set(it, a):
        if a and is_daq(a[0]):
            st = st_of("set", a[0])
            if len(a) == 1:
                names = [f for f in snapshot(st).fields
                         if f not in READ_ONLY]
                return CellArray([[n] for n in names])
            if len(a) % 2 == 0:
                err("set", "set(d,Name,Value,...) است")
            for i in range(1, len(a), 2):
                set_property("set", st,
                             text("set", a[i]).strip(),
                             a[i + 1])
            return snapshot(st)
        ref = chan_ref(a[0]) if a else None
        if ref is not None:
            st = REG[ref[0]]
            if len(a) == 1:
                return CellArray([["Range"], ["Coupling"],
                                  ["TerminalConfig"]])
            if len(a) % 2 == 0:
                err("set", "set(ch,Name,Value,...) است")
            out = None
            for i in range(1, len(a), 2):
                out = set_chan_property(
                    "set", st, ref[1],
                    text("set", a[i]).strip(), a[i + 1])
            return out
        return ORIG["set"](it, a)

    def b_class(it, a):
        if a and is_daq(a[0]):
            return "daq.interfaces.DataAcquisition"
        if a and chan_ref(a[0]) is not None:
            return "daq.Channel"  # guess, labelled
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and is_daq(a[0]) and len(a) == 2:
            want = text("isa", a[1]).strip()
            return one(1 if want in (
                "daq.interfaces.DataAcquisition",
                "DataAcquisition", "handle") else 0)
        return ORIG["isa"](it, a)

    def b_isvalid(it, a):
        if a and daq_id(a[0]) is not None:
            return one(1 if daq_id(a[0]) in REG else 0)
        return ORIG["isvalid"](it, a)

    def b_isobject(it, a):
        if a and (is_daq(a[0]) or chan_ref(a[0]) is not None):
            return one(1)
        return ORIG["isobject"](it, a)

    METHODS = ["addinput", "addoutput", "addbidirectional",
               "removechannel", "read", "write", "readwrite",
               "preload", "start", "stop", "flush",
               "addtrigger", "addclock", "resetcounters",
               "delete"]

    def b_properties(it, a):
        if a and is_daq(a[0]):
            st = st_of("properties", a[0])
            names = [f for f in snapshot(st).fields
                     if f not in ("DaqId", "DaqClass")]
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def b_methods(it, a):
        if a and is_daq(a[0]):
            return CellArray([[n] for n in METHODS])
        return ORIG["methods"](it, a)

    def b_fieldnames(it, a):
        if a and is_daq(a[0]):
            st = st_of("fieldnames", a[0])
            names = [f for f in snapshot(st).fields
                     if f not in ("DaqId", "DaqClass")]
            return CellArray([[n] for n in names])
        return ORIG["fieldnames"](it, a)

    def b_delete(it, a):
        if a and all(is_daq(x) for x in a):
            for x in a:
                delete_one(st_of("delete", x))
            return one(1)
        return ORIG["delete"](it, a)

    # ---------- registration ----------
    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def keep(name, fn, note, arity=None):
        """Override keeping the original help example."""
        import mr as _m
        help_text = ORIG_HELP.get(name, name)
        lines = help_text.splitlines()
        ex = [l for l in lines if l.startswith("مثال:")]
        head = lines[0] if lines else name
        help_text = head + "\n" + note
        if ex and "مثال:" not in note:
            help_text += "\n" + ex[0]
        reg(name, fn, help_text,
            arity or ORIG_ARITY.get(name, (-1, 1)))

    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)

    reg("daq", b_daq,
        "d = daq(vendor)\nشیء DataAcquisition می‌سازد.\n"
        "مثال: d=daq('ni'); s=d.Rate", (-1, 1))
    reg("daqlist", b_daqlist,
        "list = daqlist([vendor])\nجدول دستگاه‌های DAQ "
        "(شبیه‌سازی‌شدهٔ آشکار).\n"
        "مثال: s=height(daqlist('ni'))", (-1, 1))
    reg("daqvendorlist", b_daqvendorlist,
        "list = daqvendorlist\nجدول فروشنده‌های DAQ.\n"
        "مثال: s=height(daqvendorlist())", (0, 1))
    reg("daqreset", b_daqreset,
        "daqreset\nزیرسامانهٔ DAQ را بازنشانی می‌کند.\n"
        "مثال: d=daq('mcc'); s=daqreset()>=1", (0, 1))
    reg("daqhelp", b_daqhelp,
        "daqhelp\nراهنمای واسط DAQ.\n"
        "مثال: s=numel(daqhelp())>0", (-1, 1))
    reg("daqsupport", b_daqsupport,
        "daqsupport([vendor])\nفروشنده‌های پشتیبانی‌شده.\n"
        "مثال: s=numel(daqsupport())", (-1, 1))
    reg("resetcounters", b_resetcounters,
        "resetcounters(d)\nشمارنده‌های ورودی را بازنشانی "
        "می‌کند.\nمثال: d=daq('ni'); "
        "addinput(d,'Dev1','ctr0','Counter'); "
        "s=resetcounters(d)", (1, 1))
    reg("startForeground", b_start_foreground,
        "startForeground(d,numScans)\nاکتساب پیش‌زمینهٔ "
        "قدیمی.\nمثال: d=daq('ni'); "
        "addinput(d,'Dev1','ai0','Voltage'); "
        "s=startForeground(d,5)", (2, 1))
    reg("addinput", adder("input"),
        "ch = addinput(d,device,channel,type)\nکانال ورودی "
        "می‌افزاید.\nمثال: d=daq('ni'); "
        "ch=addinput(d,'Dev1','ai0','Voltage'); s=ch.Index",
        (4, 1))
    reg("addoutput", adder("output"),
        "ch = addoutput(d,device,channel,type)\nکانال خروجی "
        "می‌افزاید.\nمثال: d=daq('ni'); "
        "ch=addoutput(d,'Dev1','ao0','Voltage'); "
        "s=ch.Index", (4, 1))
    reg("addbidirectional", adder("bidirectional"),
        "ch = addbidirectional(d,device,channel,'Digital')\n"
        "کانال دیجیتال دوسویه می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addbidirectional(d,'Dev1',"
        "'port0/line0','Digital'); s=ch.Index", (4, 1))
    reg("addtrigger", connection("triggers"),
        "addtrigger(d,type,role,source,destination)\nاتصال "
        "تریگر می‌افزاید.\nمثال: d=daq('ni'); "
        "s=addtrigger(d,'Digital','StartTrigger',"
        "'Dev1/PFI0','External')", (5, 1))
    reg("addclock", connection("clocks"),
        "addclock(d,type,role,source,destination)\nاتصال "
        "کلاک می‌افزاید.\nمثال: d=daq('ni'); "
        "s=addclock(d,'Digital','ScanClock','Dev1/PFI1',"
        "'External')", (5, 1))
    reg("removechannel", b_removechannel,
        "removechannel(d,index)\nکانال را حذف می‌کند.\n"
        "مثال: d=daq('ni'); addinput(d,'Dev1','ai0',"
        "'Voltage'); w=removechannel(d,1); "
        "s=w.NumChannels", (2, 1))
    reg("readwrite", b_readwrite,
        "data = readwrite(d,outputData)\nهم‌زمان می‌نویسد و "
        "می‌خواند.\nمثال: d=daq('ni'); "
        "addinput(d,'Dev1','ai0','Voltage'); "
        "addoutput(d,'Dev1','ao0','Voltage'); "
        "r=readwrite(d,[1;2;3]); s=r(2)", (-1, 3))
    reg("preload", b_preload,
        "preload(d,data)\nدادهٔ خروجی را پیش‌بار می‌کند.\n"
        "مثال: d=daq('ni'); addoutput(d,'Dev1','ao0',"
        "'Voltage'); s=preload(d,[1;2])", (2, 1))
    reg("getscandata", b_getscandata,
        "data = getscandata(d,numScans)\nاسکن‌های ورودی را "
        "می‌خواند.\nمثال: d=daq('ni'); "
        "addinput(d,'Dev1','ai0','Voltage'); "
        "r=getscandata(d,4); s=size(r,1)", (2, 1))
    reg("inputSingleScan", b_input_single,
        "data = inputSingleScan(d)\nیک اسکن ورودی می‌خواند.\n"
        "مثال: d=daq('ni'); addinput(d,'Dev1','ai0',"
        "'Voltage'); r=inputSingleScan(d); s=r(1)", (1, 1))
    reg("outputSingleScan", b_output_single,
        "outputSingleScan(d,data)\nیک اسکن خروجی می‌نویسد "
        "(با سنجش بازه).\n"
        "مثال: d=daq('ni'); addoutput(d,'Dev1','ao0',"
        "'Voltage'); s=outputSingleScan(d,2)", (2, 1))
    reg("queueOutputData", b_queue_output,
        "queueOutputData(d,data)\nدادهٔ خروجی را صف می‌کند.\n"
        "مثال: d=daq('ni'); addoutput(d,'Dev1','ao0',"
        "'Voltage'); s=queueOutputData(d,[1;2;3])", (2, 1))
    reg("startBackground", b_start_background,
        "startBackground(d[,numScans])\nاکتساب پس‌زمینه را "
        "آغاز می‌کند.\nمثال: d=daq('ni'); "
        "addinput(d,'Dev1','ai0','Voltage'); "
        "s=startBackground(d,10)", (-1, 1))
    reg("trigger", b_trigger,
        "trigger(d)\nتریگر دستی می‌فرستد.\n"
        "مثال: d=daq('ni'); addinput(d,'Dev1','ai0',"
        "'Voltage'); startBackground(d); s=trigger(d)",
        (1, 1))
    reg("addAnalogInputChannel",
        legacy_adder("addAnalogInputChannel", "Voltage",
                     "input"),
        "ch = addAnalogInputChannel(d,device,channel)\nکانال "
        "ورودی آنالوگ (قدیمی) می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addAnalogInputChannel(d,"
        "'Dev1','ai1'); s=ch.Index", (3, 1))
    reg("addAnalogOutputChannel",
        legacy_adder("addAnalogOutputChannel", "Voltage",
                     "output"),
        "ch = addAnalogOutputChannel(d,device,channel)\n"
        "کانال خروجی آنالوگ (قدیمی) می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addAnalogOutputChannel(d,"
        "'Dev1','ao1'); s=ch.Index", (3, 1))
    reg("addDigitalChannel",
        legacy_adder("addDigitalChannel", "Digital",
                     "bidirectional"),
        "ch = addDigitalChannel(d,device,channel)\nکانال "
        "دیجیتال (قدیمی) می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addDigitalChannel(d,'Dev1',"
        "'port0/line1'); s=ch.Index", (3, 1))
    reg("addCounterInputChannel",
        legacy_adder("addCounterInputChannel", "Counter",
                     "input"),
        "ch = addCounterInputChannel(d,device,channel)\n"
        "کانال ورودی شمارنده (قدیمی) می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addCounterInputChannel(d,"
        "'Dev1','ctr0'); s=ch.Index", (3, 1))
    reg("addAudioInputChannel",
        legacy_adder("addAudioInputChannel", "Audio",
                     "input"),
        "ch = addAudioInputChannel(d,device,channel)\nکانال "
        "ورودی صوتی (قدیمی) می‌افزاید.\n"
        "مثال: d=daq('ni'); ch=addAudioInputChannel(d,"
        "'Dev1','ai2'); s=ch.Index", (3, 1))

    keep("read", b_read,
         "گام ۶۹۳: روی شیء DAQ اسکن می‌خواند (timetable "
         "پیش‌فرض، OutputFormat='Matrix' ماتریس)؛ روی "
         "ورودی دیگر رفتار پیشین.\n"
         "مثال: d=daq('ni'); d.Rate=4; "
         "addinput(d,'Dev1','ai0','Voltage'); "
         "r=read(d,4); s=r.Dev1_ai0(2)", (-1, 3))
    keep("write", b_write,
         "گام ۶۹۳: روی شیء DAQ خروجی را با سنجش بازه "
         "می‌نویسد؛ روی ورودی دیگر رفتار پیشین.")
    keep("start", b_start,
         "گام ۶۹۳: روی شیء DAQ اکتساب پس‌زمینه را آغاز "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.")
    keep("stop", b_stop,
         "گام ۶۹۳: روی شیء DAQ اکتساب پس‌زمینه را متوقف "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.")
    keep("flush", b_flush,
         "گام ۶۹۳: روی شیء DAQ بافر ورودی و صف خروجی را "
         "خالی می‌کند؛ روی ورودی دیگر رفتار پیشین.")
    keep("get", b_get,
         "گام ۶۹۳: ویژگی زندهٔ شیء DAQ و کانال را "
         "می‌خواند؛ روی ورودی دیگر رفتار پیشین.")
    keep("set", b_set,
         "گام ۶۹۳: ویژگی شیء DAQ و کانال را با اعتبارسنجی "
         "می‌نویسد؛ روی ورودی دیگر رفتار پیشین.")
    keep("class", b_class,
         "گام ۶۹۳: کلاس شیء DAQ را می‌دهد؛ روی ورودی "
         "دیگر رفتار پیشین.")
    keep("isa", b_isa,
         "گام ۶۹۳: isa روی شیء DAQ؛ روی ورودی دیگر رفتار "
         "پیشین.")
    keep("isvalid", b_isvalid,
         "گام ۶۹۳: isvalid روی شیء DAQ (پس از delete "
         "نادرست)؛ روی ورودی دیگر رفتار پیشین.")
    keep("isobject", b_isobject,
         "گام ۶۹۳: isobject روی شیء DAQ و کانال؛ روی "
         "ورودی دیگر رفتار پیشین.")
    keep("properties", b_properties,
         "گام ۶۹۳: ویژگی‌های شیء DAQ؛ روی ورودی دیگر "
         "رفتار پیشین.")
    keep("methods", b_methods,
         "گام ۶۹۳: متدهای شیء DAQ؛ روی ورودی دیگر رفتار "
         "پیشین.")
    keep("fieldnames", b_fieldnames,
         "گام ۶۹۳: میدان‌های شیء DAQ؛ روی ورودی دیگر "
         "رفتار پیشین.")
    keep("delete", b_delete,
         "گام ۶۹۳: شیء DAQ را حذف و tombstone می‌کند؛ "
         "روی ورودی دیگر رفتار پیشین.")
    return S
