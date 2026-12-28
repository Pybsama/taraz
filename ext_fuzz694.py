"""گام ۶۹۴ — هستهٔ Image Acquisition Toolbox (لاین ۲).

در PHASES-fa.md عبارت Image Acquisition صفر بار آمده است.
در آغاز لاین شمار builtinها ۵۴۶۵ بود و غیبت هر ۲۴ نام زیر
پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ
این فایل دقیقاً ۲۴ است. قراردادها از صفحات رسمی MathWorks:
imaqhwinfo اطلاعات سخت‌افزار موجود و نام adaptorها را
می‌دهد و videoinput(adaptor[,deviceID[,format]]) شیء
videoinput می‌سازد و DeviceID پیش‌فرض ۱ است و
VideoResolution به‌صورت [width height] است
(https://www.mathworks.com/help/releases/R2022a/imaq/videoinput.html
و https://www.mathworks.com/help/imaq/acquisition-using-any-hardware.html)؛
getdata فریم‌های اکتساب‌شده را به workspace می‌آورد و
peekdata تازه‌ترین داده و getsnapshot یک فریم فوری و
triggerconfig پیکربندی تریگر (immediate/manual/hardware) و
triggerinfo پیکربندی‌های موجود و getselectedsource منبع
برگزیده و islogging/isrunning وضعیت و flushdata تخلیهٔ
بافر و imaqmontage نمایش مونتاژ و chunkDataInfo از R2024a و
commands برای دوربین GigE/GenICam است (همان صفحه)؛
imaqfind شیءها و imaqreset قطع و حذف همهٔ شیءها و
imaqregister ثبت adaptor شخص ثالث است
(https://www.mathworks.com/help/releases/R2022a/imaq/device-connection.html)؛
preview/stoppreview/closepreview پیش‌نمایش زنده و imaqhelp
راهنمای شیء و propinfo ویژگی‌هاست
(https://ch.mathworks.com/help/imaq/image-preview-and-device-configuration.html)؛
imaqmem حافظهٔ فریم (FrameMemoryLimit/FrameMemoryUsed) را
محدود/نمایش می‌دهد و imaqsupport اطلاعات تشخیصی می‌دهد و
imageAcquisitionExplorer جای imaqtool حذف‌شده را گرفته است.
هستهٔ واقعی: رجیستری حالت، اعتبارسنجی adaptor و deviceID و
format و ROI و نوع تریگر و فضای رنگ، فریم قطعی شبیه‌سازی‌شده
به‌جای سخت‌افزار (پیکسل سطر r ستون c باند b فریم k، صفرمبنا:
mod(3(r+1)+5(c+1)+7b+11k,256))، بافر فریم برای
getdata/peekdata/flushdata و برش ROI. شیء ساختار با ImaqId
است و FramesPerTrigger و TriggerRepeat و ROIPosition و
ReturnedColorSpace از فیلد ساختار همگام می‌شوند (D1)؛
preview/start/stop/trigger/propinfo/obj2mfile/isvalid از
پیش معنای دیگر دارند و dispatch روی آن‌ها نیست (D2)؛
سخت‌افزار واقعی نیست (D3). انحراف‌ها D1 تا D8 در
fuzz694-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست نخورد.
"""
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    cat = "Image Acquisition Toolbox"

    REG = {}
    REGISTERED = []
    NEXT = [694000]
    MEM = {"limit": 536870912.0}
    ADAPTORS = ("winvideo", "linuxvideo", "macvideo",
                "gige", "gentl", "dcam")
    COLORSPACES = ("rgb", "grayscale", "ycbcr422",
                   "ycbcr444", "bayer")
    FMT_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*)"
                        r"(?:_(\d+)x(\d+))?$")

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

    # ---------- object state ----------
    def new_state(adaptor, device_id, fmt, width, height):
        NEXT[0] += 1
        st = {"id": NEXT[0], "adaptor": adaptor,
              "device": device_id, "format": fmt,
              "width": width, "height": height,
              "frame": 0, "buffer": [], "running": 0,
              "logging": 0, "previewing": 0,
              "frames_per_trigger": 10, "trigger_repeat": 0,
              "roi": [0, 0, width, height],
              "colorspace": "grayscale"
              if fmt.lower().startswith("mono") else "rgb",
              "trigger_type": "immediate",
              "trigger_source": "none",
              "trigger_condition": "none"}
        REG[st["id"]] = st
        return st

    def bands(st):
        return 1 if st["colorspace"] == "grayscale" else 3

    def obj(st):
        f = {"ImaqClass": "videoinput",
             "ImaqId": one(st["id"]),
             "AdaptorName": st["adaptor"],
             "DeviceID": one(st["device"]),
             "VideoFormat": st["format"],
             "VideoResolution": np.array(
                 [[float(st["width"]), float(st["height"])]]),
             "ROIPosition": np.array(
                 [[float(v) for v in st["roi"]]]),
             "ReturnedColorSpace": st["colorspace"],
             "NumberOfBands": one(bands(st)),
             "FramesPerTrigger": one(st["frames_per_trigger"]),
             "TriggerRepeat": one(st["trigger_repeat"]),
             "TriggerType": st["trigger_type"],
             "FramesAvailable": one(len(st["buffer"])),
             "FramesAcquired": one(st["frame"])}
        return struct(f)

    def state_of(name, v):
        if not isinstance(v, StructArray):
            err(name, "شیء videoinput لازم است")
        d = v.data[0][0]
        if "ImaqId" not in d:
            err(name, "شیء videoinput لازم است")
        iid = int(np.asarray(d["ImaqId"], dtype=float)
                  .ravel()[0])
        if iid not in REG:
            err(name, "شیء videoinput ناشناخته است")
        st = REG[iid]
        # settable properties sync back from the struct (D1)
        if "FramesPerTrigger" in d:
            n = float(np.asarray(d["FramesPerTrigger"],
                                 dtype=float).ravel()[0])
            if n < 1 or n != int(n):
                err(name, "FramesPerTrigger صحیح مثبت است")
            st["frames_per_trigger"] = int(n)
        if "TriggerRepeat" in d:
            n = float(np.asarray(d["TriggerRepeat"],
                                 dtype=float).ravel()[0])
            if n < 0 or n != int(n):
                err(name, "TriggerRepeat صحیح نامنفی است")
            st["trigger_repeat"] = int(n)
        if "ROIPosition" in d:
            roi = np.asarray(d["ROIPosition"],
                             dtype=float).ravel()
            if roi.size != 4 or np.any(roi != np.floor(roi)):
                err(name, "ROIPosition چهار صحیح است")
            x, y, w, h = (int(v) for v in roi)
            if x < 0 or y < 0 or w < 1 or h < 1 or \
                    x + w > st["width"] or \
                    y + h > st["height"]:
                err(name, "ROIPosition بیرون فریم است")
            st["roi"] = [x, y, w, h]
        if "ReturnedColorSpace" in d:
            cs = text_of(d["ReturnedColorSpace"])
            if cs is None or cs.lower() not in COLORSPACES:
                err(name, "ReturnedColorSpace ناشناخته است")
            st["colorspace"] = cs.lower()
        return st

    # ---------- deterministic simulated frame ----------
    def frame(st, k):
        x, y, w, h = st["roi"]
        r = np.arange(y, y + h).reshape(-1, 1, 1)
        c = np.arange(x, x + w).reshape(1, -1, 1)
        b = np.arange(bands(st)).reshape(1, 1, -1)
        img = np.mod(3 * (r + 1) + 5 * (c + 1) + 7 * b
                     + 11 * k, 256).astype(float)
        return img[:, :, 0] if bands(st) == 1 else img

    def stack(st, ks):
        imgs = [frame(st, k) for k in ks]
        if bands(st) == 1:
            return np.stack(imgs, axis=2)
        return np.stack(imgs, axis=3)

    def acquire(st, n):
        ks = list(range(st["frame"], st["frame"] + n))
        st["frame"] += n
        st["buffer"].extend(ks)
        return ks

    def count(name, v, default):
        if v is None:
            return default
        n = num(name, v)
        if n < 1 or n != int(n):
            err(name, "شمار فریم صحیح مثبت است")
        return int(n)

    # ---------- discovery / construction ----------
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
                "ToolboxVersion": "simulated"})
        adaptor = adaptor_of("imaqhwinfo", a[0])
        if len(a) == 2:
            dev = count("imaqhwinfo", a[1], 1)
            return struct({
                "AdaptorName": adaptor,
                "DeviceID": one(dev),
                "DeviceName": f"{adaptor}-simulated-{dev}",
                "SupportedFormats": CellArray(
                    [["YUY2_640x480", "MJPG_1280x720",
                      "Mono8_640x480", "RGB24_640x480"]])})
        return struct({
            "AdaptorName": adaptor,
            "DeviceIDs": np.array([[1.0]]),
            "DeviceInfo": f"{adaptor}-simulated-1"})

    def b_videoinput(it, a):
        if not 1 <= len(a) <= 3:
            err("videoinput",
                "videoinput(adaptor[,deviceID[,format]]) است")
        adaptor = adaptor_of("videoinput", a[0])
        device = count("videoinput", a[1], 1) \
            if len(a) >= 2 else 1
        fmt = text("videoinput", a[2]).strip() \
            if len(a) == 3 else "YUY2_640x480"
        m = FMT_RE.match(fmt)
        if not m:
            err("videoinput", f"format ناشناخته {fmt}")
        width = int(m.group(2)) if m.group(2) else 640
        height = int(m.group(3)) if m.group(3) else 480
        if width < 1 or height < 1:
            err("videoinput", "ابعاد format مثبت است")
        return obj(new_state(adaptor, device, fmt,
                             width, height))

    def b_imaqfind(it, a):
        if len(a) == 2:
            prop = text("imaqfind", a[0]).strip()
            val = text("imaqfind", a[1]).strip()
            if prop.lower() != "type" or \
                    val.lower() != "videoinput":
                return np.zeros((1, 0))
        elif a:
            err("imaqfind", "imaqfind(['Type','videoinput'])"
                            " است")
        ids = sorted(REG)
        return np.array([[float(i) for i in ids]]) \
            if ids else np.zeros((1, 0))

    def b_imaqreset(it, a):
        n = len(REG)
        REG.clear()
        return one(n)

    def b_imaqregister(it, a):
        if len(a) == 1:
            path = text("imaqregister", a[0]).strip()
            if not path:
                err("imaqregister", "مسیر adaptor تهی نمی‌شود")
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

    # ---------- acquisition ----------
    def b_getsnapshot(it, a):
        if len(a) != 1:
            err("getsnapshot", "getsnapshot(vid) است")
        st = state_of("getsnapshot", a[0])
        img = frame(st, st["frame"])
        st["frame"] += 1
        return img

    def b_getdata(it, a):
        if not 1 <= len(a) <= 2:
            err("getdata", "getdata(vid[,numFrames]) است")
        st = state_of("getdata", a[0])
        n = count("getdata", a[1], st["frames_per_trigger"]) \
            if len(a) == 2 else st["frames_per_trigger"]
        # no start/trigger dispatch (D2): acquisition is
        # synchronous and frames pass through the buffer (D5)
        acquire(st, n)
        ks, st["buffer"] = st["buffer"][:n], st["buffer"][n:]
        return stack(st, ks)

    def b_peekdata(it, a):
        if not 1 <= len(a) <= 2:
            err("peekdata", "peekdata(vid[,numFrames]) است")
        st = state_of("peekdata", a[0])
        n = count("peekdata", a[1], 1) if len(a) == 2 else 1
        if len(st["buffer"]) < n:
            acquire(st, n - len(st["buffer"]))
        return stack(st, st["buffer"][-n:])

    def b_flushdata(it, a):
        if len(a) != 1:
            err("flushdata", "flushdata(vid) است")
        st = state_of("flushdata", a[0])
        n = len(st["buffer"])
        st["buffer"] = []
        return one(n)

    def flag(name, key):
        def fn(it, a):
            if len(a) != 1:
                err(name, f"{name}(vid) است")
            return one(state_of(name, a[0])[key])
        return fn

    def stop_preview(name):
        def fn(it, a):
            if len(a) != 1:
                err(name, f"{name}(vid) است")
            st = state_of(name, a[0])
            was = st["previewing"]
            st["previewing"] = 0
            return one(was)
        return fn

    # ---------- trigger / source / info ----------
    def b_triggerconfig(it, a):
        if not 2 <= len(a) <= 4:
            err("triggerconfig",
                "triggerconfig(vid,type[,source,condition])"
                " است")
        st = state_of("triggerconfig", a[0])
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
        state_of("triggerinfo", a[0])
        return CellArray([["immediate", "manual",
                           "hardware"]])

    def b_getselectedsource(it, a):
        if len(a) != 1:
            err("getselectedsource",
                "getselectedsource(vid) است")
        st = state_of("getselectedsource", a[0])
        return struct({
            "SourceName": f"{st['adaptor']}-source",
            "Parent": one(st["id"]), "Selected": one(1),
            "VideoFormat": st["format"]})

    def b_imaqmem(it, a):
        used = float(sum(
            len(st["buffer"]) * st["roi"][2] * st["roi"][3]
            * bands(st) for st in REG.values()))
        if len(a) == 1:
            t = text_of(a[0])
            if t is not None:
                key = t.strip()
                vals = {"FrameMemoryLimit": MEM["limit"],
                        "FrameMemoryUsed": used,
                        "MemoryLoad": 0.0}
                if key not in vals:
                    err("imaqmem", f"کلید ناشناخته {key}")
                return one(vals[key])
            limit = num("imaqmem", a[0])
            if limit <= 0:
                err("imaqmem", "FrameMemoryLimit مثبت است")
            MEM["limit"] = limit
        elif a:
            err("imaqmem", "imaqmem([limit|key]) است")
        return struct({"FrameMemoryLimit": one(MEM["limit"]),
                       "FrameMemoryUsed": one(used),
                       "MemoryLoad": one(0)})

    def b_imaqmontage(it, a):
        if len(a) != 1:
            err("imaqmontage", "imaqmontage(frames) است")
        data = np.asarray(as_array(a[0]), dtype=float)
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
            return out
        if data.ndim == 4:
            h, w, b, n = data.shape
            cols = int(np.ceil(np.sqrt(n)))
            rows = int(np.ceil(n / cols))
            out = np.zeros((rows * h, cols * w, b))
            for i in range(n):
                rr, cc = divmod(i, cols)
                out[rr * h:(rr + 1) * h,
                    cc * w:(cc + 1) * w, :] = data[:, :, :, i]
            return out
        err("imaqmontage", "فریم‌ها HxWxN یا HxWxBxN است")

    def b_image_acquisition_explorer(it, a):
        # GUI app; no window is opened (D6)
        return one(len(ADAPTORS))

    def b_imaqhelp(it, a):
        if len(a) == 1 and isinstance(a[0], StructArray):
            st = state_of("imaqhelp", a[0])
            return (f"videoinput {st['adaptor']} "
                    f"device {st['device']}")
        if len(a) == 1:
            return f"imaqhelp {text('imaqhelp', a[0]).strip()}"
        if len(a) == 2:
            state_of("imaqhelp", a[0])
            return ("imaqhelp property "
                    + text("imaqhelp", a[1]).strip())
        err("imaqhelp", "imaqhelp(vid|name) است")

    def b_imaqcallback(it, a):
        # default callback: records nothing, returns 0
        return one(len(a))

    def gigecam_only(name, st):
        if st["adaptor"] not in ("gige", "gentl"):
            err(name, "فقط دوربین GigE/GenICam است")

    def b_chunk_data_info(it, a):
        if len(a) != 1:
            err("chunkDataInfo", "chunkDataInfo(vid) است")
        st = state_of("chunkDataInfo", a[0])
        gigecam_only("chunkDataInfo", st)
        return struct({"Enabled": one(0),
                       "AdaptorName": st["adaptor"]})

    def b_commands(it, a):
        if len(a) != 1:
            err("commands", "commands(vid) است")
        st = state_of("commands", a[0])
        gigecam_only("commands", st)
        return CellArray([["AcquisitionStart",
                           "AcquisitionStop"]])

    def b_imaqsupport(it, a):
        return struct({
            "InstalledAdaptors": CellArray([list(ADAPTORS)]),
            "NumObjects": one(len(REG)),
            "RegisteredAdaptors": one(len(REGISTERED))})

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("imaqhwinfo", b_imaqhwinfo,
        "info = imaqhwinfo([adaptor[,deviceID]])\nاطلاعات "
        "سخت‌افزار اکتساب تصویر را می‌دهد.\n"
        "مثال: info=imaqhwinfo(); "
        "s=numel(info.InstalledAdaptors)", (-1, 1))
    reg("imaqfind", b_imaqfind,
        "objs = imaqfind\nشیءهای اکتساب تصویر را می‌یابد.\n"
        "مثال: v=videoinput('winvideo'); "
        "s=numel(imaqfind())>=1", (-1, 1))
    reg("videoinput", b_videoinput,
        "vid = videoinput(adaptor[,deviceID[,format]])\nشیء "
        "ورودی ویدئو می‌سازد.\nمثال: "
        "v=videoinput('winvideo',1,'YUY2_640x480'); "
        "s=v.DeviceID", (-1, 1))
    reg("getsnapshot", b_getsnapshot,
        "img = getsnapshot(vid)\nیک فریم فوری می‌گیرد.\n"
        "مثال: v=videoinput('winvideo',1,'RGB24_8x6'); "
        "img=getsnapshot(v); s=size(img,1)", (1, 1))
    reg("stoppreview", stop_preview("stoppreview"),
        "stoppreview(vid)\nپیش‌نمایش را متوقف می‌کند.\n"
        "مثال: v=videoinput('winvideo'); "
        "s=stoppreview(v)", (1, 1))
    reg("closepreview", stop_preview("closepreview"),
        "closepreview(vid)\nپنجرهٔ پیش‌نمایش را می‌بندد.\n"
        "مثال: v=videoinput('winvideo'); "
        "s=closepreview(v)", (1, 1))
    reg("triggerconfig", b_triggerconfig,
        "triggerconfig(vid,type[,source,condition])\nتریگر "
        "را پیکربندی می‌کند.\nمثال: v=videoinput('gige'); "
        "c=triggerconfig(v,'manual'); "
        "s=strcmp(c.TriggerType,'manual')", (-1, 1))
    reg("triggerinfo", b_triggerinfo,
        "info = triggerinfo(vid)\nپیکربندی‌های تریگر موجود "
        "را می‌دهد.\nمثال: v=videoinput('winvideo'); "
        "s=numel(triggerinfo(v))", (1, 1))
    reg("imaqreset", b_imaqreset,
        "imaqreset\nهمهٔ شیءهای اکتساب تصویر را قطع و حذف "
        "می‌کند.\nمثال: v=videoinput('winvideo'); "
        "s=imaqreset()>=1", (0, 1))
    reg("imaqmem", b_imaqmem,
        "out = imaqmem([limit|key])\nحافظهٔ فریم را محدود/"
        "نمایش می‌دهد.\nمثال: m=imaqmem(); "
        "s=m.FrameMemoryLimit>0", (-1, 1))
    reg("getdata", b_getdata,
        "frames = getdata(vid[,numFrames])\nفریم‌های "
        "اکتساب‌شده را می‌آورد.\nمثال: "
        "v=videoinput('winvideo',1,'RGB24_8x6'); "
        "f=getdata(v,3); s=size(f,4)", (-1, 1))
    reg("peekdata", b_peekdata,
        "frames = peekdata(vid[,numFrames])\nتازه‌ترین "
        "فریم‌ها را می‌دهد.\nمثال: "
        "v=videoinput('winvideo',1,'RGB24_8x6'); "
        "f=peekdata(v,2); s=size(f,4)", (-1, 1))
    reg("flushdata", b_flushdata,
        "flushdata(vid)\nبافر فریم را تخلیه می‌کند.\n"
        "مثال: v=videoinput('winvideo',1,'RGB24_8x6'); "
        "peekdata(v,2); s=flushdata(v)", (1, 1))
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
        "می‌کند.\nمثال: v=videoinput('winvideo',1,"
        "'Mono8_8x6'); f=getdata(v,4); m=imaqmontage(f); "
        "s=size(m,1)", (1, 1))
    reg("imaqregister", b_imaqregister,
        "imaqregister(file)\nadaptor شخص ثالث را ثبت "
        "می‌کند.\nمثال: s=imaqregister('myadaptor.dll')>=1",
        (-1, 1))
    reg("imageAcquisitionExplorer",
        b_image_acquisition_explorer,
        "imageAcquisitionExplorer\nبرنامهٔ کاوش اکتساب تصویر "
        "را می‌گشاید.\nمثال: s=imageAcquisitionExplorer()>0",
        (0, 1))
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
    return S
