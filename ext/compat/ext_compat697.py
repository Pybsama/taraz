# -*- coding: utf-8 -*-
"""گام ۶۹۷ — سازگاری Image Acquisition Toolbox: نقص‌های
D1 تا D8 گام ۶۹۴ (fuzz694-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz694 و ext_compat693؛ mr.py
دست نخورد. هر override درون هستهٔ ۶۹۴ را از closure
می‌خواند تا سبد فازینگ ۶۹۴ صفر بماند. قراردادها از
صفحات رسمی MathWorks: videoinput و imaqhwinfo و
imaqfind و imaqreset و imaqregister و start/stop و
delete (https://www.mathworks.com/help/releases/R2022b/imaq/device-connection.html)؛
getdata و peekdata و getsnapshot و set و islogging و
isrunning و isvalid و wait و flushdata و obj2mfile و
imaqmontage و trigger و triggerconfig و triggerinfo
(https://www.mathworks.com/help/releases/R2022b/imaq/acquisition-using-any-hardware.html)؛
preview و closepreview و stoppreview و propinfo و
getselectedsource و imaqhelp
(https://ch.mathworks.com/help/imaq/image-preview-and-device-configuration.html).
نام تازه‌ای افزوده نشد: نامزدهای ispreviewing و
imaqdisp و setverify در صفحات رسمی بالا سند نداشتند و
غیبتشان از BUILTINS پیش از ساخت وریفای شد (۵۴۹۳ نام).
هر جا حدس است برچسب خورده: Timeout پیش‌فرض ۱۰،
مهر زمانی شبیه‌سازی‌شده یک ثانیه بر فریم، پیش‌فرض‌های
منبع (Exposure و مانند آن)، MemoryLoad درصدی.

D1 نیمه‌بسته: انتساب ویژگی با قلاب
_HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV گام ۶۹۳ حفظ
شد) اعتبارسنجی و به رجیستری همگام می‌شود و عکس تازه
برمی‌گردد؛ ویژگی خواندنی‌تنها و ناشناخته خطاست و
ROIPosition همان لحظه سنجیده می‌شود. get و set مقدار
زنده می‌دهند و class و isa و isvalid و isobject و
properties و methods و fieldnames روی شیء و منبع کار
می‌کنند و رجیستری مرجع است (عکس کهنه برنمی‌گرداند).
خواندن مستقیم v.FramesAcquired عکس لحظه‌ای است و
سنجاق است، چون قلاب خواندن فیلد در موتور نیست.
D2 نیمه‌بسته: preview و start و stop و trigger و wait
و propinfo و obj2mfile روی شیء videoinput dispatch
می‌شوند و روی ورودی دیگر معنای پیشین را دارند.
سنجاق D2 گام ۶۹۴ برداشته شد. ماندهٔ سنجاق: خروجی
عددی preview به‌جای دستهٔ گرافیکی.
D3 نیمه‌بسته: سخت‌افزار واقعی نیست و ساختگی ادعا
نمی‌شود: Transport='simulated-analytic' در هر عکس و
imaqhwinfo آشکار است و فقط DeviceID=1 شبیه‌سازی‌شدهٔ
هر adaptor پذیرفته می‌شود و format فقط خانواده‌های
شناخته‌شده را می‌پذیرد. فهرست سخت‌افزار واقعی سیستم
سنجاق است.
D4 نیمه‌بسته: triggerinfo آرایهٔ ساختار پیکربندی و
imaqfind آرایهٔ ساختار شیءها و فریم‌ها uint8 و
getdata چندخروجی [frames,time,metadata] دارد و
imaqmontage ماتریس uint8 می‌دهد. سنجاق D4 گام ۶۹۴
برداشته شد. ماندهٔ سنجاق: توابع بی‌خروجی MATLAB
(flushdata و مانند آن) این‌جا مقدار عددی برمی‌گردانند.
D5 نیمه‌بسته: start و trigger و wait و isrunning و
islogging حالت واقعی دارند؛ تریگر manual تا trigger
داده نمی‌دهد و getdata/peekdata در آن حالت خطاست و
callbackهای StartFcn و StopFcn و TriggerFcn و
FramesAcquiredFcn واقعاً صدا زده می‌شوند. سنجاق D5
گام ۶۹۴ برداشته شد. ماندهٔ سنجاق: تولید هم‌زمان و
قطعی است و تریگر hardware رویدادی ندارد و
getdata بی‌start در حالت immediate برای سبد فازینگ
۶۹۴ همچنان فریم می‌سازد.
D6 نیمه‌بسته: ویژگی‌های منبع دوربین (Exposure و Gain
و Brightness و Contrast) روی getselectedsource با
انتساب و get/set کار می‌کنند و LoggingMode و
DiskLogger ثبت می‌شوند و commands و chunkDataInfo
فقط gige/gentl‌اند. ماندهٔ سنجاق: imaq.VideoDevice
نقطه‌دار و بلوک Simulink و پنجرهٔ
imageAcquisitionExplorer و بارگذاری واقعی adaptor در
imaqregister نیست و DiskLogger فایلی نمی‌نویسد.
D7 نیمه‌بسته: سقف imaqmem اجرا می‌شود (تولید فریم
فراتر از FrameMemoryLimit خطاست و MemoryLoad از بافر
حساب می‌شود) و FrameGrabInterval گام فریم و Timeout
ثبت و در خطای انتظار ذکر می‌شود و ROIPosition هنگام
انتساب سنجیده می‌شود. سنجاق D7 گام ۶۹۴ برداشته شد.
ماندهٔ سنجاق: نرخ فریم واقعی و انتظار دیواری نیست.
D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد و
tombstone می‌گذارد و isvalid پس از آن نادرست است و
خواندن از شیء حذف‌شده خطاست و imaqreset همه را
tombstone و پاک می‌کند و رویداد callback هست. متد
نقطه‌ای v.getsnapshot مرز موتور ماند و سنجاق است.
"""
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
    CAT = "Image Acquisition Toolbox"
    S = {}

    # ---- core internals of step 694, read from closures ----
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

    for _n in ("videoinput getdata imaqmem imaqregister "
               "commands triggerconfig").split():
        _collect(ORIG[_n])

    REG = CORE["REG"]
    MEM = CORE["MEM"]
    REGISTERED = CORE["REGISTERED"]
    ADAPTORS = CORE["ADAPTORS"]
    COLORSPACES = CORE["COLORSPACES"]
    core_obj = CORE["obj"]
    core_frame = CORE["frame"]
    bands = CORE["bands"]
    new_state = CORE["new_state"]

    OV = {}       # ImaqId -> overlay dict (D1/D5/D6/D7)
    TOMB = {}     # ImaqId -> snapshot dict of deleted (D8)
    LAST_IT = [None]
    FMT_FAMILIES = ("yuy2", "mjpg", "mono8", "mono16",
                    "rgb24", "rgb32", "y8", "y16", "bayer")
    FMT_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*)"
                        r"(?:_(\d+)x(\d+))?$")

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

    def struct(f):
        return StructArray(list(f), [[f]])

    # ---------- identity / overlay / snapshot (D1/D3) ----
    def imaq_id(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if "ImaqId" not in d or \
                d.get("ImaqClass") != "videoinput":
            return None
        try:
            return int(np.asarray(d["ImaqId"], dtype=float)
                       .ravel()[0])
        except Exception:
            return None

    def is_imaq(v):
        iid = imaq_id(v)
        return iid is not None and (iid in REG or iid in TOMB)

    def source_ref(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if d.get("ImaqClass") != "videosource" \
                or "ImaqId" not in d:
            return None
        try:
            iid = int(np.asarray(d["ImaqId"], dtype=float)
                      .ravel()[0])
        except Exception:
            return None
        return iid if iid in REG else None

    def ov(st):
        return OV.setdefault(st["id"], {
            "grab_interval": 1,
            "timeout": 10.0,          # guess, labelled
            "logging_mode": "memory",
            "disk_logger": "",
            "start_fcn": None, "stop_fcn": None,
            "trigger_fcn": None, "frames_fcn": None,
            "frames_count": 1,
            "timer_fcn": None, "timer_period": 1.0,
            "user_data": np.zeros((0, 0)),
            "name": f"{st['adaptor']}-{st['device']}",
            "cb_count": 0, "cb_error": "",
            "triggers_done": 0, "trigger_base": None,
            "times": {},              # frame k -> rel time
            # source defaults: guesses, labelled
            "source": {"Exposure": -6.0, "Gain": 0.0,
                       "Brightness": 128.0,
                       "Contrast": 128.0},
        })

    def snapshot(st):
        out = core_obj(st)
        d = out.data[0][0]
        o = ov(st)
        extra = {
            "Name": o["name"],
            "FrameGrabInterval": one(o["grab_interval"]),
            "Timeout": one(o["timeout"]),
            "LoggingMode": o["logging_mode"],
            "DiskLogger": o["disk_logger"],
            "SelectedSourceName": f"{st['adaptor']}-source",
            "StartFcn": o["start_fcn"]
            if o["start_fcn"] is not None else "",
            "StopFcn": o["stop_fcn"]
            if o["stop_fcn"] is not None else "",
            "TriggerFcn": o["trigger_fcn"]
            if o["trigger_fcn"] is not None else "",
            "FramesAcquiredFcn": o["frames_fcn"]
            if o["frames_fcn"] is not None else "",
            "FramesAcquiredFcnCount": one(o["frames_count"]),
            "TimerFcn": o["timer_fcn"]
            if o["timer_fcn"] is not None else "",
            "TimerPeriod": one(o["timer_period"]),
            "UserData": o["user_data"],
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

    def source_snapshot(st):
        o = ov(st)
        f = {"ImaqClass": "videosource",
             "ImaqId": one(st["id"]),
             "SourceName": f"{st['adaptor']}-source",
             "Parent": one(st["id"]), "Selected": one(1),
             "VideoFormat": st["format"]}
        for k, v in o["source"].items():
            f[k] = one(v)
        return struct(f)

    def st_of(name, v):
        iid = imaq_id(v)
        if iid is None:
            err(name, "شیء videoinput لازم است")
        if iid in TOMB:
            err(name, "شیء videoinput حذف شده است (D8)")
        if iid not in REG:
            err(name, "شیء videoinput ناشناخته است")
        # registry is authoritative; a stale snapshot copy
        # never reverts properties (D1)
        return REG[iid]

    # ---------- property write sync (D1/D6/D7) ----------
    READ_ONLY = {
        "ImaqId", "ImaqClass", "AdaptorName", "DeviceID",
        "VideoFormat", "VideoResolution", "NumberOfBands",
        "TriggerType", "FramesAvailable", "FramesAcquired",
        "SelectedSourceName", "CallbackCount",
        "LastCallbackError", "Transport",
    }

    def set_fcn(name, o, key, v):
        if is_handle(v):
            o[key] = v
        else:
            t = text(name, v).strip()
            o[key] = t if t else None

    def pos_int(name, prop, v, lo=1):
        n = num(name, v)
        if n < lo or n != int(n):
            err(name, f"{prop} صحیح و دست‌کم {lo} است")
        return int(n)

    def set_property(name, st, prop, v):
        o = ov(st)
        if prop in READ_ONLY:
            err(name, f"ویژگی {prop} خواندنی‌تنهاست (D1)")
        if prop == "FramesPerTrigger":
            st["frames_per_trigger"] = pos_int(
                name, prop, v)
        elif prop == "TriggerRepeat":
            st["trigger_repeat"] = pos_int(name, prop, v, 0)
        elif prop == "ROIPosition":
            roi = np.asarray(as_array(v), dtype=float).ravel()
            if roi.size != 4 or np.any(roi != np.floor(roi)):
                err(name, "ROIPosition چهار صحیح است")
            x, y, w, h = (int(q) for q in roi)
            if x < 0 or y < 0 or w < 1 or h < 1 or \
                    x + w > st["width"] or \
                    y + h > st["height"]:
                err(name, "ROIPosition بیرون فریم است (D7)")
            st["roi"] = [x, y, w, h]
        elif prop == "ReturnedColorSpace":
            cs = text(name, v).strip().lower()
            if cs not in COLORSPACES:
                err(name, "ReturnedColorSpace ناشناخته است")
            st["colorspace"] = cs
        elif prop == "FrameGrabInterval":
            o["grab_interval"] = pos_int(name, prop, v)
        elif prop == "Timeout":
            t = num(name, v)
            if t <= 0:
                err(name, "Timeout مثبت است")
            o["timeout"] = t
        elif prop == "LoggingMode":
            m = text(name, v).strip().lower()
            if m not in ("memory", "disk", "memory&disk"):
                err(name, "LoggingMode برابر memory یا disk "
                          "یا memory&disk است")
            o["logging_mode"] = m
        elif prop == "DiskLogger":
            o["disk_logger"] = text(name, v).strip()
        elif prop == "Name":
            o["name"] = text(name, v).strip()
        elif prop in ("StartFcn", "StopFcn", "TriggerFcn",
                      "FramesAcquiredFcn", "TimerFcn"):
            set_fcn(name, o, {
                "StartFcn": "start_fcn", "StopFcn": "stop_fcn",
                "TriggerFcn": "trigger_fcn",
                "FramesAcquiredFcn": "frames_fcn",
                "TimerFcn": "timer_fcn"}[prop], v)
        elif prop == "FramesAcquiredFcnCount":
            o["frames_count"] = pos_int(name, prop, v)
        elif prop == "TimerPeriod":
            t = num(name, v)
            if t <= 0:
                err(name, "TimerPeriod مثبت است")
            o["timer_period"] = t
        elif prop == "UserData":
            o["user_data"] = v
        else:
            err(name, f"ویژگی ناشناخته {prop} (D1)")

    def set_source_property(name, st, prop, v):
        o = ov(st)
        if prop in o["source"]:
            # range is a labelled guess, never hardware truth
            val = num(name, v)
            if not -20.0 <= val <= 1000.0:
                err(name, f"{prop} بیرون بازهٔ شبیه‌سازی است")
            o["source"][prop] = val
        elif prop in ("ImaqId", "ImaqClass", "SourceName",
                      "Parent", "Selected", "VideoFormat"):
            err(name, f"ویژگی منبع {prop} خواندنی‌تنهاست (D1)")
        else:
            err(name, f"ویژگی منبع ناشناخته {prop} (D6)")
        return source_snapshot(st)

    def assign_hook(value, prop, val):
        iid = imaq_id(value)
        if iid is not None and iid in REG:
            st = REG[iid]
            set_property("set", st, prop, val)
            return snapshot(st)
        ref = source_ref(value)
        if ref is not None:
            return set_source_property("set", REG[ref],
                                       prop, val)
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- frame production, memory, callbacks ----
    def frame_bytes(st):
        return st["roi"][2] * st["roi"][3] * bands(st)

    def mem_used():
        return float(sum(len(st["buffer"]) * frame_bytes(st)
                         for st in REG.values()))

    def check_memory(name, st, n):
        if mem_used() + n * frame_bytes(st) > MEM["limit"]:
            err(name, "FrameMemoryLimit گام ۶۹۷: حافظهٔ فریم "
                      f"({MEM['limit']:g} بایت) پر می‌شود (D7)")

    def call_fcn(it, st, fcn, event_type):
        runner = it if it is not None else LAST_IT[0]
        if runner is None or fcn is None:
            return
        o = ov(st)
        o["cb_count"] += 1
        event = struct({"Type": event_type,
                        "FramesAvailable":
                        one(len(st["buffer"])),
                        "FramesAcquired": one(st["frame"])})
        try:
            if is_handle(fcn):
                runner.call_handle(fcn, [snapshot(st), event],
                                   0)
            elif isinstance(fcn, str) and fcn:
                runner.call_named(fcn, [snapshot(st), event],
                                  0)
        except Exception as exc:  # recorded, never hidden
            o["cb_error"] = str(exc)

    def produce(it, st, n, name="getdata"):
        """Log n frames into the buffer (D5/D7)."""
        check_memory(name, st, n)
        o = ov(st)
        if o["trigger_base"] is None:
            o["trigger_base"] = st["frame"]
        ks = []
        for _ in range(n):
            k = st["frame"]
            ks.append(k)
            # simulated timestamp: 1 s per frame, labelled
            o["times"][k] = float(k - o["trigger_base"])
            st["frame"] += o["grab_interval"]
            st["buffer"].append(k)
        if o["frames_fcn"] is not None:
            for _ in range(n // o["frames_count"]):
                call_fcn(it, st, o["frames_fcn"],
                         "FramesAcquired")
        return ks

    def stack_uint8(st, ks):
        imgs = [core_frame(st, k) for k in ks]
        axis = 2 if bands(st) == 1 else 3
        return np.stack(imgs, axis=axis).astype(np.uint8)

    def count(name, v, default):
        if v is None:
            return default
        return pos_int(name, "numFrames", v)

    def maybe_finish(st):
        o = ov(st)
        if not st["buffer"] and st["running"] and (
                st["trigger_type"] == "immediate"
                or o["triggers_done"]
                > st["trigger_repeat"]):
            st["running"] = 0
            st["logging"] = 0

    def require_data(name, st, n):
        """Ensure n buffered frames or raise (D5)."""
        if len(st["buffer"]) >= n:
            return
        if st["trigger_type"] != "immediate":
            err(name, f"تریگر {st['trigger_type']} منتظر "
                      f"trigger است؛ Timeout="
                      f"{ov(st)['timeout']:g} (D5/D7)")
        # immediate without start still produces: the
        # step-694 fuzz basket pins that shape (D5 note)
        produce(LAST_IT[0], st, n - len(st["buffer"]), name)

    # ---------- discovery / construction (D3/D4) -------
    def adaptor_of(name, v):
        t = text(name, v).strip().lower()
        if t not in ADAPTORS:
            err(name, f"adaptor باید {' یا '.join(ADAPTORS)}"
                      " باشد")
        return t

    def b_imaqhwinfo(it, a):
        if len(a) > 2:
            err("imaqhwinfo", "imaqhwinfo([adaptor[,id]]) است")
        if not a:
            return struct({
                "InstalledAdaptors": CellArray([list(ADAPTORS)]),
                "MATLABVersion": "simulated",
                "ToolboxName": "Image Acquisition Toolbox",
                "ToolboxVersion": "simulated",
                "Transport": "simulated-analytic"})
        adaptor = adaptor_of("imaqhwinfo", a[0])
        if len(a) == 2:
            dev = count("imaqhwinfo", a[1], 1)
            if dev != 1:
                err("imaqhwinfo", "فقط DeviceID=1 "
                                  "شبیه‌سازی‌شده هست (D3)")
            return struct({
                "AdaptorName": adaptor,
                "DeviceID": one(dev),
                "DeviceName": f"{adaptor}-simulated-1 "
                              "(no hardware)",
                "SupportedFormats": CellArray(
                    [["YUY2_640x480", "MJPG_1280x720",
                      "Mono8_640x480", "RGB24_640x480"]]),
                "VideoInputConstructor":
                f"videoinput('{adaptor}', 1)",
                "Transport": "simulated-analytic"})
        return struct({
            "AdaptorName": adaptor,
            "DeviceIDs": np.array([[1.0]]),
            "DeviceInfo": f"{adaptor}-simulated-1 "
                          "(no hardware)",
            "Transport": "simulated-analytic"})

    def b_videoinput(it, a):
        if not 1 <= len(a) <= 3:
            err("videoinput",
                "videoinput(adaptor[,deviceID[,format]]) است")
        adaptor = adaptor_of("videoinput", a[0])
        device = count("videoinput", a[1], 1) \
            if len(a) >= 2 else 1
        if device != 1:
            err("videoinput", "فقط DeviceID=1 "
                              "شبیه‌سازی‌شده هست (D3)")
        fmt = text("videoinput", a[2]).strip() \
            if len(a) == 3 else "YUY2_640x480"
        m = FMT_RE.match(fmt)
        if not m or m.group(1).lower() not in FMT_FAMILIES:
            err("videoinput", f"format ناشناخته {fmt} (D3)")
        width = int(m.group(2)) if m.group(2) else 640
        height = int(m.group(3)) if m.group(3) else 480
        if width < 1 or height < 1:
            err("videoinput", "ابعاد format مثبت است")
        return snapshot(new_state(adaptor, device, fmt,
                                  width, height))

    def b_imaqfind(it, a):
        sts = [REG[i] for i in sorted(REG)]
        if len(a) == 2:
            prop = text("imaqfind", a[0]).strip()
            val = text("imaqfind", a[1]).strip()
            kept = []
            for st in sts:
                d = snapshot(st).data[0][0]
                if prop.lower() == "type":
                    if val.lower() == "videoinput":
                        kept.append(st)
                    continue
                if prop not in d:
                    err("imaqfind", f"ویژگی ناشناخته {prop}")
                got = d[prop]
                got = got if isinstance(got, str) else \
                    str(np.asarray(got, dtype=float)
                        .ravel()[0])
                if got.lower() == val.lower():
                    kept.append(st)
            sts = kept
        elif a:
            err("imaqfind", "imaqfind(['Type','videoinput'])"
                            " است")
        if not sts:
            return StructArray(["ImaqId", "ImaqClass"], [[]])
        rows = [snapshot(st).data[0][0] for st in sts]
        # MATLAB Type property name for the filter above
        return StructArray(list(rows[0]), [rows])

    def delete_one(st):
        st["running"] = 0
        st["logging"] = 0
        st["previewing"] = 0
        TOMB[st["id"]] = snapshot(st).data[0][0]
        REG.pop(st["id"], None)
        OV.pop(st["id"], None)

    def b_imaqreset(it, a):
        n = len(REG)
        for st in list(REG.values()):
            delete_one(st)
        return one(n)

    def b_imaqregister(it, a):
        if len(a) == 1:
            path = text("imaqregister", a[0]).strip()
            if not path.lower().endswith(
                    (".dll", ".so", ".dylib")):
                err("imaqregister", "فایل adaptor باید "
                                    ".dll/.so/.dylib باشد")
            if path not in REGISTERED:
                REGISTERED.append(path)
            return one(len(REGISTERED))
        if len(a) == 2 and \
                text("imaqregister", a[0]).strip().lower() \
                == "unregister":
            path = text("imaqregister", a[1]).strip()
            if path in REGISTERED:
                REGISTERED.remove(path)
            return one(len(REGISTERED))
        err("imaqregister",
            "imaqregister(file) یا ('unregister',file) است")

    # ---------- acquisition (D4/D5) ---------------------
    def b_getsnapshot(it, a):
        if len(a) != 1:
            err("getsnapshot", "getsnapshot(vid) است")
        st = st_of("getsnapshot", a[0])
        img = core_frame(st, st["frame"]).astype(np.uint8)
        st["frame"] += ov(st)["grab_interval"]
        return img

    def b_getdata(it, a):
        if not 1 <= len(a) <= 2:
            err("getdata", "getdata(vid[,numFrames]) است")
        LAST_IT[0] = it
        st = st_of("getdata", a[0])
        n = count("getdata", a[1], st["frames_per_trigger"]) \
            if len(a) == 2 else st["frames_per_trigger"]
        require_data("getdata", st, n)
        ks = st["buffer"][:n]
        st["buffer"] = st["buffer"][n:]
        o = ov(st)
        times = np.array([[o["times"].get(k, float(k))]
                          for k in ks], dtype=float)
        meta_rows = [{
            "AbsTime": one(float(k)),
            "FrameNumber": one(k + 1),
            "RelativeFrame": one(i + 1),
            "TriggerIndex": one(o["triggers_done"])}
            for i, k in enumerate(ks)]
        meta = StructArray(list(meta_rows[0]), [meta_rows])
        maybe_finish(st)
        return multi_out(it, [stack_uint8(st, ks), times,
                              meta])

    def b_peekdata(it, a):
        if not 1 <= len(a) <= 2:
            err("peekdata", "peekdata(vid[,numFrames]) است")
        LAST_IT[0] = it
        st = st_of("peekdata", a[0])
        n = count("peekdata", a[1], 1) if len(a) == 2 else 1
        require_data("peekdata", st, n)
        return stack_uint8(st, st["buffer"][-n:])

    def b_flushdata(it, a):
        if len(a) != 1:
            err("flushdata", "flushdata(vid) است")
        st = st_of("flushdata", a[0])
        n = len(st["buffer"])
        st["buffer"] = []
        ov(st)["trigger_base"] = None
        maybe_finish(st)
        return one(n)

    def flag(name, key):
        def fn(it, a):
            if len(a) != 1:
                err(name, f"{name}(vid) است")
            return one(st_of(name, a[0])[key])
        return fn

    # ---------- preview / start / stop / trigger (D2/D5) -
    def b_preview(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["preview"](it, a)
        st = st_of("preview", a[0])
        st["previewing"] = 1
        return one(1)

    def stop_preview(name):
        def fn(it, a):
            if len(a) != 1:
                err(name, f"{name}(vid) است")
            st = st_of(name, a[0])
            was = st["previewing"]
            st["previewing"] = 0
            return one(was)
        return fn

    def log_batch(it, st):
        o = ov(st)
        o["triggers_done"] += 1
        o["trigger_base"] = st["frame"]
        st["logging"] = 1
        produce(it, st, st["frames_per_trigger"], "start")
        call_fcn(it, st, o["trigger_fcn"], "Trigger")

    def b_start(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["start"](it, a)
        LAST_IT[0] = it
        st = st_of("start", a[0])
        if st["running"]:
            err("start", "از پیش در حال اجراست")
        o = ov(st)
        o["triggers_done"] = 0
        st["running"] = 1
        call_fcn(it, st, o["start_fcn"], "Start")
        if st["trigger_type"] == "immediate":
            for _ in range(st["trigger_repeat"] + 1):
                log_batch(it, st)
        return one(1)

    def b_stop(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["stop"](it, a)
        LAST_IT[0] = it
        st = st_of("stop", a[0])
        was = st["running"]
        st["running"] = 0
        st["logging"] = 0
        call_fcn(it, st, ov(st)["stop_fcn"], "Stop")
        return one(was)

    def b_trigger(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["trigger"](it, a)
        LAST_IT[0] = it
        st = st_of("trigger", a[0])
        if st["trigger_type"] != "manual":
            err("trigger", "trigger فقط برای تریگر manual "
                           "است (D5)")
        if not st["running"]:
            err("trigger", "نخست start لازم است")
        if ov(st)["triggers_done"] > st["trigger_repeat"]:
            err("trigger", "TriggerRepeat تمام شده است")
        log_batch(it, st)
        return one(1)

    def b_wait(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["wait"](it, a)
        st = st_of("wait", a[0])
        o = ov(st)
        if st["running"] and not st["buffer"] and \
                st["trigger_type"] != "immediate" and \
                o["triggers_done"] <= st["trigger_repeat"]:
            err("wait", "انتظار تریگر "
                        f"{st['trigger_type']}؛ Timeout="
                        f"{o['timeout']:g} (D5/D7)")
        st["running"] = 0
        st["logging"] = 0
        return one(1)

    # ---------- trigger / source / info (D4/D6) ---------
    def b_triggerconfig(it, a):
        if not 2 <= len(a) <= 4:
            err("triggerconfig",
                "triggerconfig(vid,type[,source,condition])"
                " است")
        st = st_of("triggerconfig", a[0])
        typ = text("triggerconfig", a[1]).strip().lower()
        if typ not in ("immediate", "manual", "hardware"):
            err("triggerconfig",
                "type باید immediate/manual/hardware باشد")
        src = text("triggerconfig", a[2]).strip() \
            if len(a) >= 3 else "none"
        cond = text("triggerconfig", a[3]).strip() \
            if len(a) == 4 else "none"
        if typ == "hardware" and (not src or src == "none"):
            err("triggerconfig",
                "تریگر hardware منبع می‌خواهد")
        st["trigger_type"] = typ
        st["trigger_source"] = src
        st["trigger_condition"] = cond
        return struct({"TriggerType": typ,
                       "TriggerSource": src,
                       "TriggerCondition": cond})

    def b_triggerinfo(it, a):
        if len(a) != 1:
            err("triggerinfo", "triggerinfo(vid) است")
        st_of("triggerinfo", a[0])
        rows = [{"TriggerType": t,
                 "TriggerSource": "none" if t != "hardware"
                 else "hardware",
                 "TriggerCondition": "none"}
                for t in ("immediate", "manual", "hardware")]
        return StructArray(list(rows[0]), [rows])

    def b_getselectedsource(it, a):
        if len(a) != 1:
            err("getselectedsource",
                "getselectedsource(vid) است")
        return source_snapshot(st_of("getselectedsource",
                                     a[0]))

    def b_propinfo(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["propinfo"](it, a)
        st = st_of("propinfo", a[0])
        d = snapshot(st).data[0][0]
        if len(a) == 1:
            rows = {k: struct({"Type": "property",
                               "ReadOnly": one(
                                   1 if k in READ_ONLY
                                   else 0)})
                    for k in d}
            return struct(rows)
        prop = text("propinfo", a[1]).strip()
        if prop not in d:
            err("propinfo", f"ویژگی ناشناخته {prop}")
        return struct({
            "Type": "property",
            "ReadOnly": one(1 if prop in READ_ONLY else 0),
            "DefaultValue": d[prop]})

    def b_obj2mfile(it, a):
        if not a or not is_imaq(a[0]):
            return ORIG["obj2mfile"](it, a)
        st = st_of("obj2mfile", a[0])
        o = ov(st)
        lines = [
            f"vid = videoinput('{st['adaptor']}', "
            f"{st['device']}, '{st['format']}');",
            f"vid.FramesPerTrigger = "
            f"{st['frames_per_trigger']};",
            f"vid.TriggerRepeat = {st['trigger_repeat']};",
            f"vid.ROIPosition = [{st['roi'][0]} "
            f"{st['roi'][1]} {st['roi'][2]} {st['roi'][3]}];",
            f"vid.ReturnedColorSpace = "
            f"'{st['colorspace']}';",
            f"vid.FrameGrabInterval = {o['grab_interval']};",
            f"triggerconfig(vid, '{st['trigger_type']}');",
        ]
        # code text returned; no file is written (D6 note)
        return "\n".join(lines)

    def b_imaqmem(it, a):
        used = mem_used()
        if len(a) == 1:
            t = text_of(a[0])
            if t is not None:
                key = t.strip()
                vals = {"FrameMemoryLimit": MEM["limit"],
                        "FrameMemoryUsed": used,
                        # percent: labelled guess
                        "MemoryLoad":
                        100.0 * used / MEM["limit"]
                        if MEM["limit"] else 0.0}
                if key not in vals:
                    err("imaqmem", f"کلید ناشناخته {key}")
                return one(vals[key])
            limit = num("imaqmem", a[0])
            if limit <= 0:
                err("imaqmem", "FrameMemoryLimit مثبت است")
            MEM["limit"] = limit
        elif a:
            err("imaqmem", "imaqmem([limit|key]) است")
        return struct({
            "FrameMemoryLimit": one(MEM["limit"]),
            "FrameMemoryUsed": one(used),
            "MemoryLoad": one(100.0 * used / MEM["limit"]
                              if MEM["limit"] else 0.0)})

    def b_imaqmontage(it, a):
        if len(a) != 1:
            err("imaqmontage", "imaqmontage(frames) است")
        raw = as_array(a[0])
        data = np.asarray(raw, dtype=float)
        if data.ndim == 2:
            data = data[:, :, None]
        if data.ndim == 3:
            h, w, n = data.shape
            cols = int(np.ceil(np.sqrt(n)))
            rows = int(np.ceil(n / cols))
            out = np.zeros((rows * h, cols * w))
            for i in range(n):
                rr, cc = divmod(i, cols)
                out[rr * h:(rr + 1) * h,
                    cc * w:(cc + 1) * w] = data[:, :, i]
        elif data.ndim == 4:
            h, w, b, n = data.shape
            cols = int(np.ceil(np.sqrt(n)))
            rows = int(np.ceil(n / cols))
            out = np.zeros((rows * h, cols * w, b))
            for i in range(n):
                rr, cc = divmod(i, cols)
                out[rr * h:(rr + 1) * h,
                    cc * w:(cc + 1) * w, :] = data[:, :, :, i]
        else:
            err("imaqmontage", "فریم‌ها HxWxN یا HxWxBxN است")
        if getattr(raw, "dtype", None) == np.uint8:
            return out.astype(np.uint8)
        return out

    def b_image_acquisition_explorer(it, a):
        # GUI app; no window is opened (D6)
        return one(len(ADAPTORS))

    def b_imaqhelp(it, a):
        if len(a) == 1 and isinstance(a[0], StructArray):
            st = st_of("imaqhelp", a[0])
            return (f"videoinput {st['adaptor']} "
                    f"device {st['device']} "
                    f"format {st['format']} "
                    f"transport simulated-analytic")
        if len(a) == 1:
            return f"imaqhelp {text('imaqhelp', a[0]).strip()}"
        if len(a) == 2:
            st_of("imaqhelp", a[0])
            return ("imaqhelp property "
                    + text("imaqhelp", a[1]).strip())
        err("imaqhelp", "imaqhelp(vid|name) است")

    def b_imaqcallback(it, a):
        # default callback: records the event type only
        return one(len(a))

    def gigecam_only(name, st):
        if st["adaptor"] not in ("gige", "gentl"):
            err(name, "فقط دوربین GigE/GenICam است")

    def b_chunk_data_info(it, a):
        if len(a) != 1:
            err("chunkDataInfo", "chunkDataInfo(vid) است")
        st = st_of("chunkDataInfo", a[0])
        gigecam_only("chunkDataInfo", st)
        return struct({"Enabled": one(0),
                       "AdaptorName": st["adaptor"],
                       "Transport": "simulated-analytic"})

    def b_commands(it, a):
        if len(a) != 1:
            err("commands", "commands(vid) است")
        st = st_of("commands", a[0])
        gigecam_only("commands", st)
        return CellArray([["AcquisitionStart",
                           "AcquisitionStop"]])

    def b_imaqsupport(it, a):
        return struct({
            "InstalledAdaptors": CellArray([list(ADAPTORS)]),
            "NumObjects": one(len(REG)),
            "RegisteredAdaptors": one(len(REGISTERED)),
            "Transport": "simulated-analytic"})

    # ---------- generic protocol (D1/D8) ----------------
    def snap_of(v):
        if is_imaq(v):
            return snapshot(st_of("get", v))
        ref = source_ref(v)
        if ref is not None:
            return source_snapshot(REG[ref])
        return None

    def b_get(it, a):
        snap = snap_of(a[0]) if a else None
        if snap is None:
            return ORIG["get"](it, a)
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

    def b_set(it, a):
        if a and is_imaq(a[0]):
            st = st_of("set", a[0])
            if len(a) == 1:
                names = [f for f in snapshot(st).fields
                         if f not in READ_ONLY]
                return CellArray([[n] for n in names])
            if len(a) % 2 == 0:
                err("set", "set(vid,Name,Value,...) است")
            for i in range(1, len(a), 2):
                set_property("set", st,
                             text("set", a[i]).strip(),
                             a[i + 1])
            return snapshot(st)
        ref = source_ref(a[0]) if a else None
        if ref is not None:
            st = REG[ref]
            if len(a) == 1:
                return CellArray([[n] for n in
                                  ov(st)["source"]])
            if len(a) % 2 == 0:
                err("set", "set(src,Name,Value,...) است")
            out = None
            for i in range(1, len(a), 2):
                out = set_source_property(
                    "set", st, text("set", a[i]).strip(),
                    a[i + 1])
            return out
        return ORIG["set"](it, a)

    def b_class(it, a):
        if a and is_imaq(a[0]):
            return "videoinput"
        if a and source_ref(a[0]) is not None:
            return "videosource"  # guess, labelled
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and is_imaq(a[0]) and len(a) == 2:
            want = text("isa", a[1]).strip()
            return one(1 if want in ("videoinput", "handle")
                       else 0)
        return ORIG["isa"](it, a)

    def b_isvalid(it, a):
        if a and imaq_id(a[0]) is not None:
            return one(1 if imaq_id(a[0]) in REG else 0)
        return ORIG["isvalid"](it, a)

    def b_isobject(it, a):
        if a and (is_imaq(a[0])
                  or source_ref(a[0]) is not None):
            return one(1)
        return ORIG["isobject"](it, a)

    METHODS = ["preview", "stoppreview", "closepreview",
               "start", "stop", "trigger", "wait",
               "getsnapshot", "getdata", "peekdata",
               "flushdata", "islogging", "isrunning",
               "triggerconfig", "triggerinfo",
               "getselectedsource", "propinfo", "obj2mfile",
               "imaqhelp", "delete"]

    def b_properties(it, a):
        snap = snap_of(a[0]) if a else None
        if snap is not None:
            names = [f for f in snap.fields
                     if f not in ("ImaqId", "ImaqClass")]
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def b_methods(it, a):
        if a and is_imaq(a[0]):
            return CellArray([[n] for n in METHODS])
        return ORIG["methods"](it, a)

    def b_fieldnames(it, a):
        snap = snap_of(a[0]) if a else None
        if snap is not None:
            names = [f for f in snap.fields
                     if f not in ("ImaqId", "ImaqClass")]
            return CellArray([[n] for n in names])
        return ORIG["fieldnames"](it, a)

    def b_delete(it, a):
        if a and all(is_imaq(x) for x in a):
            for x in a:
                delete_one(st_of("delete", x))
            return one(1)
        return ORIG["delete"](it, a)

    # ---------- registration ----------------------------
    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    def keep(name, fn, note, arity=None):
        help_text = ORIG_HELP.get(name, name)
        head = help_text.splitlines()[0] \
            if help_text else name
        reg(name, fn, head + "\n" + note,
            arity or ORIG_ARITY.get(name, (-1, 1)))

    V = "v=videoinput('winvideo',1,'Mono8_8x6'); "
    reg("imaqhwinfo", b_imaqhwinfo,
        "info = imaqhwinfo([adaptor[,deviceID]])\nاطلاعات "
        "سخت‌افزار اکتساب تصویر (شبیه‌سازی‌شدهٔ آشکار).\n"
        "مثال: info=imaqhwinfo(); "
        "s=numel(info.InstalledAdaptors)", (-1, 1))
    reg("imaqfind", b_imaqfind,
        "objs = imaqfind\nآرایهٔ ساختار شیءهای اکتساب "
        "تصویر.\nمثال: v=videoinput('winvideo'); "
        "s=numel(imaqfind())>=1", (-1, 1))
    reg("videoinput", b_videoinput,
        "vid = videoinput(adaptor[,deviceID[,format]])\nشیء "
        "ورودی ویدئو می‌سازد.\nمثال: "
        "v=videoinput('winvideo',1,'YUY2_640x480'); "
        "s=v.DeviceID", (-1, 1))
    reg("getsnapshot", b_getsnapshot,
        "img = getsnapshot(vid)\nیک فریم uint8 فوری "
        "می‌گیرد.\nمثال: " + V
        + "img=getsnapshot(v); s=size(img,1)", (1, 1))
    reg("stoppreview", stop_preview("stoppreview"),
        "stoppreview(vid)\nپیش‌نمایش را متوقف می‌کند.\n"
        "مثال: v=videoinput('winvideo'); preview(v); "
        "s=stoppreview(v)", (1, 1))
    reg("closepreview", stop_preview("closepreview"),
        "closepreview(vid)\nپنجرهٔ پیش‌نمایش را می‌بندد.\n"
        "مثال: v=videoinput('winvideo'); preview(v); "
        "s=closepreview(v)", (1, 1))
    reg("triggerconfig", b_triggerconfig,
        "triggerconfig(vid,type[,source,condition])\nتریگر "
        "را پیکربندی می‌کند.\nمثال: v=videoinput('gige'); "
        "c=triggerconfig(v,'manual'); "
        "s=strcmp(c.TriggerType,'manual')", (-1, 1))
    reg("triggerinfo", b_triggerinfo,
        "info = triggerinfo(vid)\nآرایهٔ ساختار "
        "پیکربندی‌های تریگر.\n"
        "مثال: v=videoinput('winvideo'); "
        "s=numel(triggerinfo(v))", (1, 1))
    reg("imaqreset", b_imaqreset,
        "imaqreset\nهمهٔ شیءهای اکتساب تصویر را قطع و حذف "
        "می‌کند.\nمثال: v=videoinput('winvideo'); "
        "s=imaqreset()>=1", (0, 1))
    reg("imaqmem", b_imaqmem,
        "out = imaqmem([limit|key])\nحافظهٔ فریم را محدود/"
        "نمایش می‌دهد (سقف اجرا می‌شود).\n"
        "مثال: m=imaqmem(); s=m.FrameMemoryLimit>0",
        (-1, 1))
    reg("getdata", b_getdata,
        "frames = getdata(vid[,numFrames])\nفریم‌های uint8 "
        "را می‌آورد؛ [frames,time,metadata] هم هست.\n"
        "مثال: " + V + "f=getdata(v,3); s=size(f,3)",
        (-1, 3))
    reg("peekdata", b_peekdata,
        "frames = peekdata(vid[,numFrames])\nتازه‌ترین "
        "فریم‌ها را می‌دهد.\nمثال: " + V
        + "f=peekdata(v,2); s=size(f,3)", (-1, 1))
    reg("flushdata", b_flushdata,
        "flushdata(vid)\nبافر فریم را تخلیه می‌کند.\n"
        "مثال: " + V + "peekdata(v,2); s=flushdata(v)",
        (1, 1))
    reg("islogging", flag("islogging", "logging"),
        "tf = islogging(vid)\nآیا در حال اکتساب است.\n"
        "مثال: v=videoinput('winvideo'); s=islogging(v)",
        (1, 1))
    reg("isrunning", flag("isrunning", "running"),
        "tf = isrunning(vid)\nآیا آمادهٔ اکتساب است.\n"
        "مثال: v=videoinput('winvideo'); s=isrunning(v)",
        (1, 1))
    reg("getselectedsource", b_getselectedsource,
        "src = getselectedsource(vid)\nمنبع ویدئوی برگزیده "
        "را می‌دهد.\nمثال: v=videoinput('winvideo'); "
        "src=getselectedsource(v); s=src.Selected", (1, 1))
    reg("imaqmontage", b_imaqmontage,
        "imaqmontage(frames)\nتوالی فریم‌ها را مونتاژ "
        "می‌کند.\nمثال: " + V
        + "f=getdata(v,4); m=imaqmontage(f); s=size(m,1)",
        (1, 1))
    reg("imaqregister", b_imaqregister,
        "imaqregister(file)\nadaptor شخص ثالث را ثبت "
        "می‌کند.\nمثال: s=imaqregister('myadaptor.dll')>=1",
        (-1, 1))
    reg("imageAcquisitionExplorer",
        b_image_acquisition_explorer,
        "imageAcquisitionExplorer\nبرنامهٔ کاوش اکتساب تصویر "
        "(پنجره‌ای نمی‌گشاید).\n"
        "مثال: s=imageAcquisitionExplorer()>0", (0, 1))
    reg("imaqhelp", b_imaqhelp,
        "imaqhelp(vid|name)\nراهنمای شیء اکتساب تصویر را "
        "می‌دهد.\nمثال: v=videoinput('winvideo'); "
        "s=numel(imaqhelp(v))>0", (-1, 1))
    reg("imaqcallback", b_imaqcallback,
        "imaqcallback(obj,event)\ncallback پیش‌فرض شیء "
        "اکتساب تصویر است.\nمثال: v=videoinput('winvideo'); "
        "s=imaqcallback(v,'start')", (-1, 1))
    reg("chunkDataInfo", b_chunk_data_info,
        "info = chunkDataInfo(vid)\nوضعیت chunk metadata "
        "را می‌دهد.\nمثال: v=videoinput('gige'); "
        "info=chunkDataInfo(v); s=info.Enabled", (1, 1))
    reg("commands", b_commands,
        "list = commands(vid)\nفرمان‌های دوربین GigE/"
        "GenICam را فهرست می‌کند.\n"
        "مثال: v=videoinput('gige'); "
        "s=numel(commands(v))", (1, 1))
    reg("imaqsupport", b_imaqsupport,
        "imaqsupport\nاطلاعات تشخیصی اکتساب تصویر را "
        "می‌دهد.\nمثال: info=imaqsupport(); "
        "s=numel(info.InstalledAdaptors)", (0, 1))

    keep("preview", b_preview,
         "گام ۶۹۷: روی شیء videoinput پیش‌نمایش را آغاز "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); s=preview(v)",
         (-1, 1))
    keep("start", b_start,
         "گام ۶۹۷: روی شیء videoinput اکتساب را آغاز "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); start(v); "
         "s=isrunning(v); stop(v)", (-1, 1))
    keep("stop", b_stop,
         "گام ۶۹۷: روی شیء videoinput اکتساب را متوقف "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); start(v); "
         "s=stop(v)", (-1, 1))
    keep("trigger", b_trigger,
         "گام ۶۹۷: روی شیء videoinput تریگر دستی "
         "می‌فرستد؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo',1,'Mono8_8x6'); "
         "triggerconfig(v,'manual'); start(v); "
         "s=trigger(v); stop(v)", (-1, 1))
    keep("wait", b_wait,
         "گام ۶۹۷: روی شیء videoinput تا پایان اکتساب "
         "می‌ایستد؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); start(v); "
         "wait(v); s=1-isrunning(v)", (-1, 1))
    keep("propinfo", b_propinfo,
         "گام ۶۹۷: ویژگی‌های شیء videoinput را شرح "
         "می‌دهد؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "p=propinfo(v,'FramesPerTrigger'); "
         "s=numel(p.Type)>0", (-1, 1))
    keep("obj2mfile", b_obj2mfile,
         "گام ۶۹۷: کد بازسازی شیء videoinput را "
         "برمی‌گرداند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "code=obj2mfile(v,'vid.m'); s=numel(code)>0",
         (-1, 1))
    keep("get", b_get,
         "گام ۶۹۷: ویژگی زندهٔ شیء videoinput و منبع را "
         "می‌خواند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=get(v,'FramesPerTrigger')", (-1, 1))
    keep("set", b_set,
         "گام ۶۹۷: ویژگی شیء videoinput و منبع را با "
         "اعتبارسنجی می‌نویسد؛ روی ورودی دیگر رفتار "
         "پیشین.\nمثال: v=set(videoinput('winvideo'),"
         "'FramesPerTrigger',5); s=v.FramesPerTrigger",
         (-1, 1))
    keep("class", b_class,
         "گام ۶۹۷: کلاس شیء videoinput را می‌دهد؛ روی "
         "ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=strcmp(class(v),'videoinput')", (-1, 1))
    keep("isa", b_isa,
         "گام ۶۹۷: isa روی شیء videoinput؛ روی ورودی "
         "دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=isa(v,'videoinput')", (-1, 1))
    keep("isvalid", b_isvalid,
         "گام ۶۹۷: isvalid روی شیء videoinput (پس از "
         "delete نادرست)؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); s=isvalid(v)",
         (-1, 1))
    keep("isobject", b_isobject,
         "گام ۶۹۷: isobject روی شیء videoinput؛ روی "
         "ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); s=isobject(v)",
         (-1, 1))
    keep("properties", b_properties,
         "گام ۶۹۷: ویژگی‌های شیء videoinput؛ روی ورودی "
         "دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=numel(properties(v))>0", (-1, 1))
    keep("methods", b_methods,
         "گام ۶۹۷: متدهای شیء videoinput؛ روی ورودی دیگر "
         "رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=numel(methods(v))>0", (-1, 1))
    keep("fieldnames", b_fieldnames,
         "گام ۶۹۷: میدان‌های شیء videoinput؛ روی ورودی "
         "دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); "
         "s=numel(fieldnames(v))>0", (-1, 1))
    keep("delete", b_delete,
         "گام ۶۹۷: شیء videoinput را حذف و tombstone "
         "می‌کند؛ روی ورودی دیگر رفتار پیشین.\n"
         "مثال: v=videoinput('winvideo'); delete(v); "
         "s=isvalid(v)", (-1, 1))
    return S
