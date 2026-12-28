"""گام ۶۹۰ — هستهٔ Data Acquisition Toolbox (لاین ۲).

در PHASES-fa.md عبارت Data Acquisition صفر بار آمده است
(Instrument Control گام ۶۸۶ بود). در آغاز لاین شمار builtinها
۵۴۲۵ بود و غیبت هر ۲۴ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۲۴ است.
قراردادها از صفحات رسمی MathWorks: daq(vendor) شیء
DataAcquisition می‌سازد و Rate پیش‌فرض ۱۰۰۰ اسکن بر ثانیه
است و read(d,seconds(1)) جدول زمانی با ارتفاع شمار اسکن و
پهنای شمار کانال می‌دهد و read(d) یک اسکن و read(d,n) n اسکن
است (https://www.mathworks.com/help/daq/daq.interfaces.dataacquisition.read.html
و https://in.mathworks.com/help/daq/acquire-data-using-ni-devices.html)؛
addinput/addoutput کانال می‌افزایند و readwrite هم‌زمان
می‌نویسد و می‌خواند و preload دادهٔ خروجی را صف می‌کند و
daqlist دستگاه‌ها و daqvendorlist فروشنده‌ها و daqreset
بازنشانی و addtrigger/addclock اتصال تریگر/کلاک و
addbidirectional کانال دیجیتال دوسویه و removechannel حذف
کانال است (https://www.mathworks.com/add-ons/DA/ و
https://in.mathworks.com/help/daq/digital-input-and-output.html و
https://se.mathworks.com/help/daq/acquire-data-and-generate-signals-at-the-same-time.html).
نام‌های قدیمی session-based (inputSingleScan و
outputSingleScan و queueOutputData و startBackground و
getscandata و addAnalogInputChannel و مانند آن) نیز مستندند
ولی واسط تازه از R2020a توصیه می‌شود. هستهٔ واقعی: رجیستری
حالت، اعتبارسنجی فروشنده و شناسهٔ کانال (ai/ao/port/line/
ctr) و نوع اندازه‌گیری، سیگنال تحلیلی قطعی به‌جای سخت‌افزار
(کانال ورودی j در اسکن i و زمان t=i/Rate: آنالوگ
sin(2π(j+1)t)، دیجیتال موج مربعی، شمارنده i(j+1)، دما
25+5sin)، حلقهٔ بازگشتی readwrite (ورودی همان خروجی
نوشته‌شده)، صف preload و شمارندهٔ اسکن. شیء ساختار با
DaqId است و Rate از فیلد ساختار همگام می‌شود (D1)؛
سخت‌افزار واقعی نیست (D3)؛ read/write/start/stop/flush از
پیش معنای دیگر دارند و dispatch DAQ روی آن‌ها نیست (D2).
انحراف‌ها D1 تا D8 در fuzz690-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد.
"""
import math
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    cat = "Data Acquisition Toolbox"

    REG = {}
    NEXT = [690000]
    VENDORS = ("ni", "mcc", "digilent")
    MEAS = ("Voltage", "Current", "Thermocouple", "RTD",
            "Strain", "Bridge", "IEPE", "Digital",
            "Counter", "Audio", "Resistance", "Capacitance")
    TEMP = ("Thermocouple", "RTD")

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

    def matrix(name, v):
        a = np.asarray(as_array(v), dtype=float)
        if a.ndim == 1:
            a = a.reshape(1, -1)
        return a

    # ---------- object state ----------
    def new_state(vendor):
        NEXT[0] += 1
        st = {"id": NEXT[0], "vendor": vendor, "rate": 1000.0,
              "running": 0, "scan": 0, "acquired": 0,
              "output": 0, "queue": [], "last_out": None,
              "channels": [], "triggers": [], "clocks": []}
        REG[st["id"]] = st
        return st

    def obj(st):
        ins = [c for c in st["channels"]
               if c["dir"] in ("input", "bidirectional")]
        outs = [c for c in st["channels"]
                if c["dir"] in ("output", "bidirectional")]
        f = {"DaqClass": "DataAcquisition",
             "DaqId": one(st["id"]), "Vendor": st["vendor"],
             "Rate": one(st["rate"]),
             "Running": one(st["running"]),
             "NumScansAcquired": one(st["acquired"]),
             "NumScansAvailable": one(len(st["queue"])),
             "NumScansOutputByHardware": one(st["output"]),
             "NumChannels": one(len(st["channels"])),
             "NumInputChannels": one(len(ins)),
             "NumOutputChannels": one(len(outs))}
        return StructArray(list(f), [[f]])

    def state_of(name, v):
        if not isinstance(v, StructArray):
            err(name, "شیء DataAcquisition لازم است")
        d = v.data[0][0]
        if "DaqId" not in d:
            err(name, "شیء DataAcquisition لازم است")
        iid = int(np.asarray(d["DaqId"], dtype=float)
                  .ravel()[0])
        if iid not in REG:
            err(name, "شیء DataAcquisition ناشناخته است")
        st = REG[iid]
        # Rate set on the struct copy syncs back (D1)
        if "Rate" in d:
            r = float(np.asarray(d["Rate"], dtype=float)
                      .ravel()[0])
            if r <= 0:
                err(name, "Rate مثبت است")
            st["rate"] = r
        return st

    def inputs(st):
        return [c for c in st["channels"]
                if c["dir"] in ("input", "bidirectional")]

    def outputs(st):
        return [c for c in st["channels"]
                if c["dir"] in ("output", "bidirectional")]

    # ---------- analytic simulated signal ----------
    def sample(st, j, meas, i):
        t = i / st["rate"]
        if meas == "Digital":
            return float(int(math.floor(t * (j + 1) * 2)) % 2)
        if meas == "Counter":
            return float(i * (j + 1))
        s = math.sin(2 * math.pi * (j + 1) * t)
        if meas in TEMP:
            return 25.0 + 5.0 * s
        if meas == "Current":
            return 0.001 * s
        return s

    def acquire(st, n):
        ins = inputs(st)
        if not ins:
            err("daq", "کانال ورودی نیست")
        rows = [[sample(st, j, c["meas"], st["scan"] + i)
                 for j, c in enumerate(ins)]
                for i in range(n)]
        st["scan"] += n
        st["acquired"] += n
        return np.array(rows, dtype=float)

    # ---------- constructors / discovery ----------
    def vendor_of(name, v):
        t = text(name, v).strip().lower()
        if t not in VENDORS:
            err(name, f"vendor باید {' یا '.join(VENDORS)} باشد")
        return t

    def b_daq(it, a):
        if len(a) > 1:
            err("daq", "daq([vendor]) است")
        vend = vendor_of("daq", a[0]) if a else "ni"
        return obj(new_state(vend))

    def b_daqlist(it, a):
        vend = vendor_of("daqlist", a[0]) if a else None
        devs = []
        for v in VENDORS:
            if vend is None or v == vend:
                devs.append(f"{v}:Dev1")
        return CellArray([devs])

    def b_daqvendorlist(it, a):
        return CellArray([list(VENDORS)])

    def b_daqreset(it, a):
        n = len(REG)
        REG.clear()
        return one(n)

    def b_daqchannellist(it, a):
        chans = [f"ai{i}" for i in range(8)] + \
                [f"ao{i}" for i in range(2)] + \
                [f"port0/line{i}" for i in range(8)] + \
                ["ctr0", "ctr1"]
        return CellArray([chans])

    # ---------- channels ----------
    CHAN_RE = re.compile(
        r"^(ai|ao|ctr)(\d+)$|^port(\d+)/line(\d+)$")

    def add_channel(name, st, device, chan, meas, direction):
        device = text(name, device).strip()
        chan = text(name, chan).strip()
        if not device:
            err(name, "شناسهٔ دستگاه تهی نمی‌شود")
        m = CHAN_RE.match(chan)
        if not m:
            err(name, f"شناسهٔ کانال ناشناخته {chan}")
        kind = m.group(1) or "port"
        if direction == "input" and kind == "ao":
            err(name, "کانال ao خروجی است")
        if direction == "output" and kind in ("ai", "ctr"):
            err(name, "کانال ai/ctr ورودی است")
        meas_c = None
        for cand in MEAS:
            if meas.lower() == cand.lower():
                meas_c = cand
        if meas_c is None:
            err(name, f"نوع اندازه‌گیری ناشناخته {meas}")
        for c in st["channels"]:
            if c["device"] == device and c["chan"] == chan:
                err(name, f"کانال {chan} از پیش افزوده شده است")
        c = {"device": device, "chan": chan, "meas": meas_c,
             "dir": direction, "index": len(st["channels"])}
        st["channels"].append(c)
        f = {"DaqId": one(st["id"]), "Device": device,
             "ID": chan, "MeasurementType": meas_c,
             "Direction": direction,
             "Index": one(c["index"] + 1)}
        return StructArray(list(f), [[f]])

    def adder(direction):
        name = {"input": "addinput", "output": "addoutput",
                "bidirectional": "addbidirectional"}[direction]

        def fn(it, a):
            if len(a) != 4:
                err(name, f"{name}(d,device,channel,type) است")
            st = state_of(name, a[0])
            meas = text(name, a[3])
            if direction == "bidirectional" and \
                    meas.lower() != "digital":
                err(name, "addbidirectional دیجیتال است")
            return add_channel(name, st, a[1], a[2], meas,
                               direction)
        return fn

    def legacy_adder(name, meas, direction):
        def fn(it, a):
            if len(a) != 3:
                err(name, f"{name}(d,device,channel) است")
            st = state_of(name, a[0])
            return add_channel(name, st, a[1], a[2], meas,
                               direction)
        return fn

    def b_removechannel(it, a):
        name = "removechannel"
        if len(a) != 2:
            err(name, "removechannel(d,index) است")
        st = state_of(name, a[0])
        if isinstance(a[1], StructArray):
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
        return obj(st)

    def connection(kind):
        name = "addtrigger" if kind == "triggers" \
            else "addclock"

        def fn(it, a):
            if len(a) != 5:
                err(name, f"{name}(d,type,role,source,"
                          "destination) است")
            st = state_of(name, a[0])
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

    # ---------- acquisition / generation ----------
    def scan_count(name, v):
        n = num(name, v)
        if n < 1 or n != int(n):
            err(name, "شمار اسکن صحیح مثبت است")
        return int(n)

    def b_getscandata(it, a):
        name = "getscandata"
        if len(a) != 2:
            err(name, "getscandata(d,numScans) است")
        st = state_of(name, a[0])
        return acquire(st, scan_count(name, a[1]))

    def b_input_single(it, a):
        name = "inputSingleScan"
        if len(a) != 1:
            err(name, "inputSingleScan(d) است")
        st = state_of(name, a[0])
        return acquire(st, 1)

    def check_out(name, st, data):
        outs = outputs(st)
        if not outs:
            err(name, "کانال خروجی نیست")
        if data.shape[1] != len(outs):
            err(name, "پهنای داده با شمار کانال خروجی "
                      "نمی‌خواند")
        for j, c in enumerate(outs):
            if c["meas"] == "Digital" and \
                    not np.all(np.isin(data[:, j], [0.0, 1.0])):
                err(name, "خروجی دیجیتال فقط ۰ یا ۱ است")
        return data

    def b_output_single(it, a):
        name = "outputSingleScan"
        if len(a) != 2:
            err(name, "outputSingleScan(d,data) است")
        st = state_of(name, a[0])
        data = check_out(name, st, matrix(name, a[1]))
        if data.shape[0] != 1:
            err(name, "outputSingleScan یک اسکن است")
        st["last_out"] = data.copy()
        st["output"] += 1
        return one(1)

    def queue(name, st, data):
        check_out(name, st, data)
        st["queue"].extend(data.tolist())
        return one(len(st["queue"]))

    def b_preload(it, a):
        if len(a) != 2:
            err("preload", "preload(d,data) است")
        st = state_of("preload", a[0])
        return queue("preload", st, matrix("preload", a[1]))

    def b_queue_output(it, a):
        name = "queueOutputData"
        if len(a) != 2:
            err(name, "queueOutputData(d,data) است")
        st = state_of(name, a[0])
        return queue(name, st, matrix(name, a[1]))

    def b_readwrite(it, a):
        name = "readwrite"
        if len(a) != 2:
            err(name, "readwrite(d,data) است")
        st = state_of(name, a[0])
        data = check_out(name, st, matrix(name, a[1]))
        ins = inputs(st)
        if not ins:
            err(name, "کانال ورودی نیست")
        n = data.shape[0]
        # loopback: input j reads output j (cycled) (D3)
        rows = [[float(data[i, j % data.shape[1]])
                 for j in range(len(ins))]
                for i in range(n)]
        st["scan"] += n
        st["acquired"] += n
        st["output"] += n
        st["last_out"] = data.copy()
        return np.array(rows, dtype=float)

    def b_start_background(it, a):
        name = "startBackground"
        if not 1 <= len(a) <= 2:
            err(name, "startBackground(d[,numScans]) است")
        st = state_of(name, a[0])
        if st["running"]:
            err(name, "از پیش در حال اجراست")
        st["running"] = 1
        if len(a) == 2:
            # finite background run completes synchronously (D5)
            n = scan_count(name, a[1])
            acquire(st, n)
            st["running"] = 0
            return one(n)
        return one(1)

    def b_trigger(it, a):
        name = "trigger"
        if len(a) != 1:
            err(name, "trigger(d) است")
        st = state_of(name, a[0])
        if not st["running"]:
            err(name, "اجرا در جریان نیست")
        return one(1)

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("daq", b_daq,
        "d = daq(vendor)\nشیء DataAcquisition می‌سازد.\n"
        "مثال: d=daq('ni'); s=d.Rate", (-1, 1))
    reg("daqlist", b_daqlist,
        "list = daqlist([vendor])\nدستگاه‌های DAQ را فهرست "
        "می‌کند.\nمثال: s=numel(daqlist('ni'))", (-1, 1))
    reg("daqvendorlist", b_daqvendorlist,
        "list = daqvendorlist\nفروشنده‌های DAQ را فهرست "
        "می‌کند.\nمثال: s=numel(daqvendorlist())", (0, 1))
    reg("daqreset", b_daqreset,
        "daqreset\nزیرسامانهٔ DAQ را بازنشانی می‌کند.\n"
        "مثال: d=daq('mcc'); s=daqreset()>=1", (0, 1))
    reg("daqchannellist", b_daqchannellist,
        "list = daqchannellist\nکانال‌های دستگاه را فهرست "
        "می‌کند.\nمثال: s=numel(daqchannellist())", (-1, 1))
    reg("addinput", adder("input"),
        "ch = addinput(d,device,channel,type)\nکانال ورودی "
        "می‌افزاید.\nمثال: d=daq('ni'); "
        "ch=addinput(d,'Dev1','ai0','Voltage'); s=ch.Index",
        (4, 1))
    reg("addoutput", adder("output"),
        "ch = addoutput(d,device,channel,type)\nکانال خروجی "
        "می‌افزاید.\nمثال: d=daq('ni'); "
        "ch=addoutput(d,'Dev1','ao0','Voltage'); s=ch.Index",
        (4, 1))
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
        "r=readwrite(d,[1;2;3]); s=r(2)", (2, 1))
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
        "outputSingleScan(d,data)\nیک اسکن خروجی می‌نویسد.\n"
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
    return S
