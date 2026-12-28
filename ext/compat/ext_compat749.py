# -*- coding: utf-8 -*-
"""گام ۷۴۹ — سازگاری MATLAB Support Package for Arduino
Hardware (لاین ۱): نقص‌های D1 تا D8 گام ۷۴۶
(fuzz746-fa.md). ثبت با glob خودکار ext_compat* پس از
ext_fuzz746 و ext_compat745؛ mr.py دست نخورد. رجیستری
گام ۷۴۶ بسته است، پس این فایل اشیاء آردوینو را در
رجیستری کناری خودش نگه می‌دارد (IDهای بالای ۷۴۹۰۰۰۰۰۰)
و سازنده‌ها را با همان پیش‌فرض‌های مستند گام ۷۴۶
بازمی‌سازد تا کلاس و نحو متدی و انتساب ویژگی و
write/read/reset و move/start/stop/release عدد واقعی
داشته باشند. ۱۸ نام تازهٔ مستند رسمی MathWorks (غیبت
هر ۱۸ پیش از ساخت در برابر mr.BUILTINS با جمع کل ۵۹۸۴
راستی‌آزمایی شد و جمع با لاین‌های موازی در حرکت است):
readRegister و writeRegister و writeSpeed و
readAngularPosition و writeAngularPosition و lsm9ds1
و bno055 و apds9960 و hts221 و lps22hb و
readAcceleration و readAngularVelocity و
readMagneticField و readOrientation و readTemperature
و readHumidity و readPressure و readProximity.
۴۷ override: ۲۶ نام گام ۷۴۶ روی رجیستری کناری، و ۲۱
نام عمومی device و read و write و reset و start و
stop و move و release و flush و class و isa و
isobject و properties و methods و get و set و
isvalid و eq و ne و delete و copyobj با واگذاری به
رفتار پیشین برای ورودی غیرآردوینو. قراردادها از صفحه‌های رسمی
MathWorks خوانده شد: device با I2CAddress اجباری و
Bus پیش‌فرض ۰ و BitRate پیش‌فرض 100000 و
readRegister/writeRegister رجیستر I2C، shiftRegister
با read/write/reset و نبود read برای 74HC595،
stepper با move/release و dcmotor با start/stop،
pidMotor با writeSpeed/readSpeed و
writeAngularPosition/readAngularPosition، حسگرهای
lsm9ds1 و bno055 و apds9960 و hts221 و lps22hb با
readAcceleration و مانند آن، ultrasonic سه‌پین و
چهارپین با OutputFormat.
D1 بسته: class نام مستند هر شیء را می‌دهد (arduino و
servo و مانند آن)، نحو متدی و get و set و properties
و methods و isa و isobject و eq و ne و isvalid و
copyobj مستقل و delete برقرار است؛ شیء واقعی کلاس
handle نیست و دسترسی ویژگی پس از delete خطا نمی‌دهد
و سنجاق دارد و class دستگاه device حدس برچسب‌خورده
است. D2 نیمه‌بسته: رجیستری پورت شبیه‌سازی فقط
SIM* و COM4 مستند مثال‌ها را می‌پذیرد و COM999 خطا
می‌دهد و میدان‌های شبیه‌سازی AnalogVoltages و
I2CAddresses و حالت پین و PWM و نواخت نگه داشته
می‌شوند، ولی سخت‌افزار واقعی و USB و WiFi و
Bluetooth و وقفه و نویز نیست و پورت واقعی دیگری
چون COM6 نیز خطا می‌دهد و سنجاق دارد. D3 نیمه‌بسته:
ultrasonic سه‌پین و OutputFormat و دما با مقیاس
343*sqrt((273.15+T)/293.15) (در ۲۰ درجه دقیقاً ۳۴۳
گام ۷۴۶؛ تقریب برچسب‌خورده) و Timeout دارد و
EchoTime صفر یعنی پژواک نیست و Inf می‌دهد؛ پژواک
واقعی سنجیده نمی‌شود و سنجاق ماند. D4 نیمه‌بسته:
ShaftSpeed میدان شبیه‌سازی سرعت محور است و
readCount شمارش پایه به‌علاوهٔ حرکت شبیه‌سازی
ShaftSpeed*ElapsedTime*4*ppr/(2*pi) و readSpeed
دلتای Count با رمزگشایی X4 به‌علاوهٔ ShaftSpeed
می‌دهد؛ وقفهٔ واقعی نیست و انکودر ساکن سرعت صفر
دارد و سنجاق ماند. D5 بسته: write و read و reset
رجیستر شیفت روی شیء آردوینو کار می‌کند (بیت‌های
MSB-first و بردار نویسه‌ای و بایت اسکالر؛ read برای
74HC595 طبق سند خطا می‌دهد) و روی ورودی دیگر به
رفتار پیشین واگذار می‌شود؛ زمان‌بندی سریال و لچ
واقعی نیست. D6 نیمه‌بسته: writePosition و
playTone و writeDigitalPin و writePWMDutyCycle و
writePWMVoltage و resetCount و writeSpeed و
writeAngularPosition در جملهٔ بی‌خروجی تهی برمی‌گردانند
و nargout آن‌ها صفر است، ولی با انتساب مقدار
شبیه‌سازی (پالس و دوره و مانند آن) برمی‌گردانند تا
سبد فازینگ ۷۴۶ نشکند و سنجاق ماند؛ playTone صدا
نمی‌سازد. D7 نیمه‌بسته: move و release استپر و
start و stop موتور DC و حسگر و writeSpeed و
readSpeed و writeAngularPosition و
readAngularPosition موتور PID با حلقهٔ بستهٔ ایده‌آل
شبیه‌سازی (سرعت واقعی برابر هدف) کار می‌کند و روی
ورودی دیگر واگذار می‌شود؛ درایور I2C و PWM و چرخش
واقعی نیست. D8 نیمه‌بسته: device I2C با فایل
رجیستر ۲۵۶ بایتی شبیه‌سازی و readRegister و
writeRegister و حسگرهای lsm9ds1 و bno055 و
apds9960 و hts221 و lps22hb با میدان‌های
Simulated* و arduinosetup به صورت struct اطلاعات
راه‌اندازی شبیه‌سازی هست و scanI2CBus نشانی دستگاه
و افزونه را می‌بیند؛ رابط راه‌اندازی و نصب میان‌افزار
و ESP32 و CAN و gpsdev و mpu9250 و readColor و
readGesture نیست و سنجاق دارد. حدس‌های برچسب‌خورده:
رجیستری پورت شبیه‌سازی، نام کلاس device، ترتیب
بایت big-endian در precision رجیستر، واحد RPM
writeSpeed و درجهٔ writeAngularPosition، نشانی
I2C نامشخص صفر برای حسگرها جز lsm9ds1 مستند
[0x6A,0x1C]، مقیاس دمای سرعت صوت، استقلال
ShaftSpeed از Count، بازگشت مقدار شبیه‌سازی با
انتساب در توابع بی‌خروجی، برق‌دارشدن دوبارهٔ استپر
با move پس از release، برچسب پین S<n> سرووی شیلد و
کریر، و شکل struct خروجی read حسگر. هیچ معنای
ساختگی تمام‌بسته اعلام نشد.
"""
import copy
import math
import re
import struct as _struct

LIBRARIES = ["Adafruit/BNO055", "Adafruit/MotorShieldV2",
             "I2C", "RotaryEncoder", "SPI", "Serial",
             "Servo", "ShiftRegister", "Ultrasonic"]
BOARDS = {
    "Uno": (13, 5, [3, 5, 6, 9, 10, 11], [0], 5.0, 10),
    "Mega2560": (53, 15, list(range(2, 14)), [0], 5.0, 10),
    "Due": (53, 11, list(range(2, 14)), [0, 1], 3.3, 12),
    "Leonardo": (13, 5, [3, 5, 6, 9, 10, 11, 13], [0],
                 5.0, 10),
    "Nano33IoT": (13, 7, [3, 5, 6, 9, 10, 11], [0], 3.3,
                  12),
}
MODES = ("DigitalInput", "DigitalOutput", "AnalogInput",
         "PWM", "I2C", "SPI", "Servo", "RotaryEncoder",
         "Ultrasonic", "ShiftRegister", "Pullup", "Unset")
SENSORS = ("lsm9ds1", "bno055", "apds9960", "hts221",
           "lps22hb")
IMU = ("lsm9ds1", "bno055")
KINDS = ("arduino", "servo", "rotaryEncoder",
         "ultrasonic", "shiftRegister", "addon",
         "dcmotor", "stepper", "motorCarrier",
         "pidMotor", "device") + SENSORS
GENERIC_M = ("properties", "methods", "get", "set",
             "isvalid", "delete", "copyobj", "isa",
             "isobject", "eq", "ne")


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Arduino"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _title, _names in _mr._HELP_CATEGORIES:
        for _n in _names:
            ORIG_CAT.setdefault(_n, _title)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)

    S = {"objs": {}, "next": 749000001}

    PROPS = {
        "arduino": ["Port", "Board", "AvailablePins",
                    "AvailableDigitalPins",
                    "AvailablePWMPins",
                    "AvailableAnalogPins",
                    "AvailableI2CBusIDs", "Libraries",
                    "AnalogReferenceVoltage",
                    "AnalogReferenceMode",
                    "AnalogVoltages", "I2CAddresses",
                    "ADCBits", "Simulated"],
        "servo": ["Pin", "MinPulseDuration",
                  "MaxPulseDuration", "Position",
                  "PulseDuration"],
        "rotaryEncoder": ["ChannelA", "ChannelB",
                          "PulsesPerRevolution", "Count",
                          "ElapsedTime", "ShaftSpeed"],
        "ultrasonic": ["TriggerPin", "EchoPin",
                       "EchoTime", "SpeedOfSound",
                       "Temperature", "Timeout",
                       "OutputFormat"],
        "shiftRegister": ["Model", "Pins", "Value",
                          "Bits", "NumBits"],
        "addon": ["Library", "I2CAddress"],
        "dcmotor": ["MotorNumber", "Speed", "PWMValue",
                    "Direction", "Running"],
        "stepper": ["MotorNumber",
                    "StepsPerRevolution", "RPM",
                    "StepType", "StepAngle",
                    "StepPeriod", "Position", "Angle",
                    "Released"],
        "motorCarrier": ["NumDCMotors", "NumServos",
                         "NumEncoders"],
        "pidMotor": ["Channel", "Kp", "Ki", "Kd",
                     "Speed", "AngularPosition"],
        "device": ["Interface", "I2CAddress", "Bus",
                   "BitRate", "Registers", "Buffer",
                   "Released"],
    }
    for _k in SENSORS:
        PROPS[_k] = ["I2CAddress", "Bus",
                     "SamplesPerRead", "Running",
                     "Released"]
    PROPS["lsm9ds1"] += ["SimulatedAcceleration",
                         "SimulatedAngularVelocity",
                         "SimulatedMagneticField"]
    PROPS["bno055"] += ["SimulatedAcceleration",
                       "SimulatedAngularVelocity",
                       "SimulatedMagneticField",
                       "SimulatedOrientation"]
    PROPS["apds9960"] += ["SimulatedProximity"]
    PROPS["hts221"] += ["SimulatedTemperature",
                        "SimulatedHumidity"]
    PROPS["lps22hb"] += ["SimulatedTemperature",
                         "SimulatedPressure"]
    TEXT_PROPS = {"Port", "Board", "AnalogReferenceMode",
                  "Pin", "ChannelA", "ChannelB",
                  "TriggerPin", "EchoPin", "OutputFormat",
                  "Model", "Library", "StepType",
                  "Interface"}
    CELL_PROPS = {"AvailablePins", "AvailableDigitalPins",
                  "AvailablePWMPins",
                  "AvailableAnalogPins", "Libraries",
                  "Pins"}
    WRITABLE = {
        "arduino": {"AnalogVoltages", "I2CAddresses",
                    "AnalogReferenceVoltage",
                    "AnalogReferenceMode"},
        "servo": {"MinPulseDuration",
                  "MaxPulseDuration"},
        "rotaryEncoder": {"Count", "ElapsedTime",
                          "ShaftSpeed",
                          "PulsesPerRevolution"},
        "ultrasonic": {"EchoTime", "Temperature",
                       "Timeout", "OutputFormat"},
        "shiftRegister": {"Value", "Bits"},
        "addon": set(),
        "dcmotor": {"Speed"},
        "stepper": {"RPM", "StepType"},
        "motorCarrier": set(),
        "pidMotor": {"Kp", "Ki", "Kd", "Speed",
                     "AngularPosition"},
        "device": {"Registers", "Buffer"},
    }
    for _k in SENSORS:
        WRITABLE[_k] = {"I2CAddress", "Bus",
                        "SamplesPerRead"} | {
            p for p in PROPS[_k]
            if p.startswith("Simulated")}
    # fields captured from plain/nested struct edits
    SYNCABLE = {k: set(v) for k, v in WRITABLE.items()}
    SYNCABLE["servo"] |= {"Position"}
    SYNCABLE["dcmotor"] |= {"Running"}
    SYNCABLE["stepper"] |= {"Position", "Released"}
    SYNCABLE["device"] |= {"Released"}
    for _k in SENSORS:
        SYNCABLE[_k] |= {"Running", "Released"}

    METHODS = {
        "arduino": ("configurePin", "readDigitalPin",
                    "writeDigitalPin", "readVoltage",
                    "writePWMDutyCycle",
                    "writePWMVoltage", "playTone",
                    "scanI2CBus", "servo",
                    "rotaryEncoder", "ultrasonic",
                    "shiftRegister", "addon",
                    "motorCarrier", "device") + SENSORS,
        "servo": ("writePosition", "readPosition"),
        "rotaryEncoder": ("readCount", "readSpeed",
                          "resetCount"),
        "ultrasonic": ("readDistance",),
        "shiftRegister": ("read", "write", "reset"),
        "addon": ("dcmotor", "stepper", "servo"),
        "dcmotor": ("start", "stop"),
        "stepper": ("move", "release"),
        "motorCarrier": ("dcmotor", "stepper",
                         "pidMotor", "servo"),
        "pidMotor": ("writeSpeed", "readSpeed",
                     "writeAngularPosition",
                     "readAngularPosition", "release"),
        "device": ("read", "write", "readRegister",
                   "writeRegister", "release", "flush"),
        "lsm9ds1": ("read", "readAcceleration",
                    "readAngularVelocity",
                    "readMagneticField", "stop",
                    "release", "flush"),
        "bno055": ("read", "readAcceleration",
                   "readAngularVelocity",
                   "readMagneticField",
                   "readOrientation", "stop",
                   "release", "flush"),
        "apds9960": ("read", "readProximity", "stop",
                     "release", "flush"),
        "hts221": ("read", "readTemperature",
                   "readHumidity", "stop", "release",
                   "flush"),
        "lps22hb": ("read", "readTemperature",
                    "readPressure", "stop", "release",
                    "flush"),
    }
    for _k in KINDS:
        METHODS[_k] = METHODS[_k] + GENERIC_M

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def empty():
        return np.empty((0, 0))

    def nout(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    def no_out(it, value):
        """Documented no-output function: bare statement
        gets empty; assigned call gets the simulation
        value (labelled, step-746 basket)."""
        return empty() if nout(it) == 0 else value

    def scalar(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def vec(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size == 0 or not np.all(np.isfinite(a)):
            err(name, f"{what} متناهی باشد")
        return a.reshape(1, -1)

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t:
            err(name, f"{what} متن لازم است")
        return t

    def pairs(name, a):
        if len(a) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = {}
        for i in range(0, len(a), 2):
            k = text_of(a[i])
            if k is None:
                err(name, "جفت نام-مقدار لازم است")
            out[k] = a[i + 1]
        return out

    # ---------- registry / struct building ----------
    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def is_struct(v):
        return isinstance(v, StructArray)

    def id_of(v):
        if is_struct(v) and v.size == 1 and "Id" in v.fields:
            try:
                return int(np.asarray(
                    v.data[0][0]["Id"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
        return None

    def snapshot(vals):
        out = {}
        for k, v in vals.items():
            out[k] = v.copy() if isinstance(
                v, np.ndarray) else copy.deepcopy(v)
        return out

    def derived(rec):
        kind, vals = rec["kind"], rec["vals"]
        out = {}
        if kind == "servo":
            lo, hi = vals["MinPulseDuration"], \
                vals["MaxPulseDuration"]
            out["PulseDuration"] = lo + vals["Position"] \
                * (hi - lo)
        elif kind == "ultrasonic":
            t = vals["Temperature"]
            out["SpeedOfSound"] = 343.0 * math.sqrt(
                (273.15 + t) / 293.15)
        elif kind == "shiftRegister":
            value = int(vals["Value"])
            out["Bits"] = np.array(
                [[(value >> (7 - i)) & 1
                  for i in range(8)]], dtype=float)
        elif kind == "dcmotor":
            speed = vals["Speed"]
            out["PWMValue"] = float(math.floor(
                abs(speed) * 255 + 0.5))
            out["Direction"] = float(
                (speed > 0) - (speed < 0))
        elif kind == "stepper":
            sprev, rpm = vals["StepsPerRevolution"], \
                vals["RPM"]
            out["StepAngle"] = 360.0 / sprev
            out["StepPeriod"] = 60.0 / (rpm * sprev) \
                if rpm > 0 else math.inf
            out["Angle"] = vals["Position"] \
                * out["StepAngle"]
        return out

    def inject(obj, kind):
        for m in METHODS.get(kind, ()):
            if m not in obj.fields:
                obj.fields.append(m)
            if m in obj.data[0][0] and isinstance(
                    obj.data[0][0][m],
                    _mr.FunctionHandle):
                continue
            body = ("call", m, [("var", "self749"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self749": obj})
        return obj

    def build_struct(rec, obj=None):
        kind, vals = rec["kind"], rec["vals"]
        if obj is None:
            obj = rec.get("struct")
        fields = ["Type", "Id"] + PROPS[kind]
        if obj is None or id_of(obj) != rec["id"]:
            obj = StructArray(fields, [[{}]])
        obj.fields = list(fields)
        d = obj.data[0][0]
        d["Type"] = kind
        d["Id"] = sc(rec["id"])
        der = derived(rec)
        for k in PROPS[kind]:
            v = der.get(k, vals.get(k, 0.0))
            if isinstance(v, (str, np.ndarray,
                              CellArray)) or is_struct(v):
                d[k] = v
            else:
                d[k] = sc(v)
        rec["struct"] = obj
        rec["last"] = snapshot(
            {k: der.get(k, vals.get(k, 0.0))
             for k in PROPS[kind]})
        return inject(obj, kind)

    def make_obj(kind, vals, **extra):
        rec = {"id": new_id(), "kind": kind,
               "vals": vals, "deleted": False,
               "struct": None, "last": {},
               "state": {}}
        rec.update(extra)
        S["objs"][rec["id"]] = rec
        return rec

    def same_value(a, b):
        if isinstance(a, np.ndarray) or isinstance(
                b, np.ndarray):
            try:
                aa = np.asarray(a, dtype=float)
                bb = np.asarray(b, dtype=float)
            except Exception:
                return False
            return aa.shape == bb.shape and bool(
                np.allclose(aa, bb, rtol=0, atol=0,
                            equal_nan=True))
        return a == b

    def sync_from_struct(rec):
        obj = rec.get("struct")
        if obj is None or not is_struct(obj) \
                or obj.size != 1:
            return
        d, vals, last = obj.data[0][0], rec["vals"], \
            rec.get("last", {})
        # shift register: Bits edit derives Value unless
        # Value itself was edited too
        if rec["kind"] == "shiftRegister" \
                and "Bits" in d and "Value" in d:
            bits_now = np.asarray(d["Bits"],
                                  dtype=float).ravel()
            val_now = float(np.asarray(
                d["Value"], dtype=float).ravel()[0])
            if not same_value(bits_now, np.asarray(
                    last.get("Bits", []),
                    dtype=float).ravel()) \
                    and val_now == last.get("Value"):
                if bits_now.size == 8 and np.all(
                        np.isin(bits_now, [0, 1])):
                    vals["Value"] = float(sum(
                        int(b) << (7 - i) for i, b
                        in enumerate(bits_now)))
        for k in SYNCABLE.get(rec["kind"], ()):
            if k not in d or k == "Bits":
                continue
            x = d[k]
            if k in last and same_value(x, last[k]) \
                    or (k in last and isinstance(
                        last[k], (int, float))
                        and not isinstance(x, str)
                        and same_value(
                            np.asarray(x, dtype=float)
                            if not isinstance(
                                x, CellArray) else x,
                            sc(last[k]))):
                continue
            if k in TEXT_PROPS:
                if isinstance(x, str):
                    vals[k] = x
            elif isinstance(vals.get(k), np.ndarray):
                try:
                    a = np.asarray(x, dtype=float)
                    if a.size:
                        vals[k] = a.copy()
                except Exception:
                    pass
            elif isinstance(vals.get(k), (int, float)):
                try:
                    a = np.asarray(x, dtype=float)
                    if a.size == 1:
                        vals[k] = float(a.ravel()[0])
                except Exception:
                    pass

    def rec_of(v, kinds=None):
        rid = id_of(v)
        if rid is None:
            return None
        rec = S["objs"].get(rid)
        if rec is None:
            return None
        if kinds and rec["kind"] not in kinds:
            return None
        t = text_of(v.data[0][0].get("Type", ""))
        if t is not None and t != rec["kind"]:
            return None
        rec["struct"] = v
        sync_from_struct(rec)
        return rec

    def need_rec(name, v, kinds, what):
        rec = rec_of(v, kinds)
        if rec is None:
            err(name, f"{what} لازم است")
        if rec.get("deleted"):
            err(name, f"{what} حذف شده است")
        return rec

    def pin_parse(name, v):
        t = text_arg(name, v, "pin")
        m = re.fullmatch(r"([DA])(\d+)", t)
        if not m:
            err(name, f"پین ناشناخته: {t}")
        return t, m.group(1), int(m.group(2))

    def check_pin(name, rec, pin, kind, idx):
        dhi, ahi = BOARDS[rec["vals"]["Board"]][:2]
        hi = dhi if kind == "D" else ahi
        if idx < (2 if kind == "D" else 0) or idx > hi:
            err(name, f"پین {pin} روی "
                      f"{rec['vals']['Board']} نیست")

    def board_rec_of(rec):
        bid = rec.get("board_id")
        return S["objs"].get(bid) if bid else None

    def register_i2c(rec, addr):
        board = board_rec_of(rec)
        if board is not None and addr is not None:
            addrs = board["state"].setdefault("i2c", [])
            for x in np.asarray(addr, dtype=float).ravel():
                if int(x) and int(x) not in addrs:
                    addrs.append(int(x))

    def quantize(x, levels):
        return math.floor(x * levels + 0.5) / levels

    # ---------- board ----------
    def arduino_fn(it, a):
        port, board, rest = "SIM746", "Uno", list(a)
        if rest and text_of(rest[0]) is not None:
            port = text_arg("arduino", rest.pop(0),
                            "port")
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]) in BOARDS:
            board = text_arg("arduino", rest.pop(0),
                             "board")
        # simulated port registry (labelled): only SIM*
        # and the documented-example COM4 exist here
        if not (port.startswith("SIM") or port == "COM4"):
            err("arduino",
                f"برد شبیه‌سازی‌شده روی پورت {port} نیست؛ "
                "سخت‌افزار واقعی در تراز نیست")
        libs = ["I2C", "RotaryEncoder", "SPI", "Servo",
                "ShiftRegister", "Ultrasonic"]
        vref = BOARDS[board][4]
        mode = "default"
        for k, v in pairs("arduino", rest).items():
            if k == "Libraries":
                t = text_of(v)
                if t is not None:
                    libs = [x.strip() for x
                            in t.split(",") if x.strip()]
                elif isinstance(v, CellArray):
                    libs = [text_arg("arduino", c,
                                     "Libraries")
                            for row in v.data for c in row]
                else:
                    err("arduino",
                        "Libraries متن یا سلول باشد")
                for lib in libs:
                    if lib not in LIBRARIES and lib not in (
                            "MotorCarrier", "CAN",
                            "APDS9960"):
                        err("arduino",
                            f"کتابخانهٔ ناشناخته: {lib}")
            elif k == "AnalogReferenceVoltage":
                vref = scalar("arduino", v, k)
                if vref <= 0:
                    err("arduino", f"{k} مثبت باشد")
            elif k == "AnalogReferenceMode":
                mode = text_arg("arduino", v, k)
            elif k in ("BaudRate", "TraceOn",
                       "ForceBuildOn"):
                pass  # accepted, no hardware to apply to
            else:
                err("arduino", f"ویژگی ناشناخته: {k}")
        dhi, ahi, pwm, buses, _, bits = BOARDS[board]
        pins = [f"D2-D{dhi}", f"A0-A{ahi}"]
        rec = make_obj("arduino", {
            "Port": port, "Board": board,
            "AvailablePins": CellArray([pins]),
            "AvailableDigitalPins": CellArray([pins]),
            "AvailablePWMPins": CellArray(
                [[f"D{p}" for p in pwm]]),
            "AvailableAnalogPins": CellArray(
                [[f"A0-A{ahi}"]]),
            "AvailableI2CBusIDs":
                np.array([buses], dtype=float),
            "Libraries": CellArray([libs]),
            "AnalogReferenceVoltage": vref,
            "AnalogReferenceMode": mode,
            "AnalogVoltages": np.zeros((1, ahi + 1)),
            "I2CAddresses": np.zeros((1, 0)),
            "ADCBits": float(bits), "Simulated": 1.0})
        rec["state"] = {"modes": {}, "digital": {},
                        "pwm": {}, "tone": {}, "i2c": []}
        return build_struct(rec)

    def configure_pin(it, a):
        if len(a) not in (2, 3):
            err("configurePin", "برد و پین و حالت لازم است")
        rec = need_rec("configurePin", a[0],
                       ("arduino",), "برد آردوینو")
        pin, kind, idx = pin_parse("configurePin", a[1])
        check_pin("configurePin", rec, pin, kind, idx)
        if len(a) == 3:
            mode = text_arg("configurePin", a[2], "mode")
            if mode not in MODES:
                err("configurePin",
                    f"حالت ناشناخته: {mode}")
            if mode == "PWM" and idx not in BOARDS[
                    rec["vals"]["Board"]][2]:
                err("configurePin",
                    f"پین {pin} PWM نیست")
            if mode == "AnalogInput" and kind != "A":
                err("configurePin",
                    "AnalogInput پین آنالوگ می‌خواهد")
            rec["state"]["modes"][pin] = mode
            return no_out(it, mode)
        return rec["state"]["modes"].get(pin, "Unset")

    def write_digital(it, a):
        if len(a) != 3:
            err("writeDigitalPin",
                "برد و پین و مقدار لازم است")
        rec = need_rec("writeDigitalPin", a[0],
                       ("arduino",), "برد آردوینو")
        pin, kind, idx = pin_parse("writeDigitalPin",
                                   a[1])
        check_pin("writeDigitalPin", rec, pin, kind, idx)
        v = scalar("writeDigitalPin", a[2], "value")
        if v not in (0.0, 1.0):
            err("writeDigitalPin", "مقدار ۰ یا ۱ باشد")
        rec["state"]["digital"][pin] = v
        return no_out(it, sc(v))

    def read_digital(it, a):
        if len(a) != 2:
            err("readDigitalPin", "برد و پین لازم است")
        rec = need_rec("readDigitalPin", a[0],
                       ("arduino",), "برد آردوینو")
        pin, kind, idx = pin_parse("readDigitalPin", a[1])
        check_pin("readDigitalPin", rec, pin, kind, idx)
        st = rec["state"]
        if pin in st["digital"]:
            return sc(st["digital"][pin])
        return sc(1.0 if st["modes"].get(pin) == "Pullup"
                  else 0.0)

    def read_voltage(it, a):
        # sensor form delegates to the simulated field
        srec = rec_of(a[0], SENSORS) if a else None
        if srec is not None:
            err("readVoltage",
                "readVoltage حسگر در این گام نیست")
        if len(a) != 2:
            err("readVoltage", "برد و پین آنالوگ لازم است")
        rec = need_rec("readVoltage", a[0],
                       ("arduino",), "برد آردوینو")
        pin, kind, idx = pin_parse("readVoltage", a[1])
        if kind != "A":
            err("readVoltage", "پین آنالوگ لازم است")
        check_pin("readVoltage", rec, pin, kind, idx)
        volts = np.asarray(
            rec["vals"]["AnalogVoltages"],
            dtype=float).ravel()
        if idx >= volts.size:
            err("readVoltage", f"پین {pin} نیست")
        vref = rec["vals"]["AnalogReferenceVoltage"]
        v = float(volts[idx])
        if not np.isfinite(v) or v < 0 or v > vref:
            err("readVoltage",
                "ولتاژ شبیه‌سازی میان ۰ و مرجع باشد")
        levels = 2 ** int(rec["vals"]["ADCBits"])
        code = min(levels - 1,
                   math.floor(v / vref * levels))
        return sc(code / levels * vref)

    def pwm_pin(name, rec, v):
        pin, kind, idx = pin_parse(name, v)
        if kind != "D" or idx not in BOARDS[
                rec["vals"]["Board"]][2]:
            err(name, f"پین {pin} PWM نیست")
        return pin

    def write_pwm_duty(it, a):
        if len(a) != 3:
            err("writePWMDutyCycle",
                "برد و پین و چرخهٔ وظیفه لازم است")
        rec = need_rec("writePWMDutyCycle", a[0],
                       ("arduino",), "برد آردوینو")
        pin = pwm_pin("writePWMDutyCycle", rec, a[1])
        duty = scalar("writePWMDutyCycle", a[2], "duty")
        if duty < 0 or duty > 1:
            err("writePWMDutyCycle",
                "چرخهٔ وظیفه میان ۰ و ۱ باشد")
        q = quantize(duty, 255)
        rec["state"]["pwm"][pin] = q
        return no_out(it, sc(q))

    def write_pwm_voltage(it, a):
        if len(a) != 3:
            err("writePWMVoltage",
                "برد و پین و ولتاژ لازم است")
        rec = need_rec("writePWMVoltage", a[0],
                       ("arduino",), "برد آردوینو")
        pin = pwm_pin("writePWMVoltage", rec, a[1])
        vref = rec["vals"]["AnalogReferenceVoltage"]
        v = scalar("writePWMVoltage", a[2], "voltage")
        if v < 0 or v > vref:
            err("writePWMVoltage",
                "ولتاژ میان ۰ و مرجع باشد")
        q = quantize(v / vref, 255)
        rec["state"]["pwm"][pin] = q
        return no_out(it, sc(q * vref))

    def play_tone(it, a):
        if len(a) not in (3, 4):
            err("playTone", "برد و پین و بسامد لازم است")
        rec = need_rec("playTone", a[0], ("arduino",),
                       "برد آردوینو")
        pin, kind, idx = pin_parse("playTone", a[1])
        check_pin("playTone", rec, pin, kind, idx)
        freq = scalar("playTone", a[2], "frequency")
        if freq <= 0:
            err("playTone", "بسامد مثبت باشد")
        if len(a) == 4 and scalar(
                "playTone", a[3], "duration") < 0:
            err("playTone", "مدت نامنفی باشد")
        rec["state"]["tone"][pin] = freq
        return no_out(it, sc(1.0 / freq))

    def scan_i2c(it, a):
        if len(a) not in (1, 2):
            err("scanI2CBus", "برد لازم است")
        rec = need_rec("scanI2CBus", a[0], ("arduino",),
                       "برد آردوینو")
        if len(a) == 2:
            bus = scalar("scanI2CBus", a[1], "bus")
            if bus not in BOARDS[rec["vals"]["Board"]][3]:
                err("scanI2CBus", f"گذرگاه {bus:g} نیست")
        addrs = set(rec["state"].get("i2c", []))
        addrs.update(int(x) for x in np.asarray(
            rec["vals"]["I2CAddresses"],
            dtype=float).ravel() if x)
        return CellArray(
            [[f"0x{x:02X}" for x in sorted(addrs)]])

    # ---------- peripherals ----------
    def servo_fn(it, a):
        if len(a) < 2:
            err("servo", "برد و پین لازم است")
        board = rec_of(a[0], ("arduino",))
        shield = rec_of(a[0], ("addon", "motorCarrier"))
        if board is not None:
            pin, kind, idx = pin_parse("servo", a[1])
            check_pin("servo", board, pin, kind, idx)
            board_id = board["id"]
        elif shield is not None:
            channel = scalar("servo", a[1], "servonum")
            if channel != int(channel) \
                    or not 1 <= channel <= 16:
                err("servo", "شمارهٔ سروو میان ۱ و ۱۶ باشد")
            pin = f"S{int(channel)}"  # labelled guess
            board_id = shield.get("board_id")
        else:
            err("servo", "برد آردوینو لازم است")
        lo, hi = 5.44e-4, 2.4e-3
        for k, v in pairs("servo", a[2:]).items():
            if k == "MinPulseDuration":
                lo = scalar("servo", v, k)
            elif k == "MaxPulseDuration":
                hi = scalar("servo", v, k)
            else:
                err("servo", f"ویژگی ناشناخته: {k}")
        if lo <= 0 or hi <= lo:
            err("servo", "کران‌های پالس نامعتبر است")
        rec = make_obj("servo", {
            "Pin": pin, "MinPulseDuration": lo,
            "MaxPulseDuration": hi, "Position": 0.0,
            "PulseDuration": lo}, board_id=board_id)
        return build_struct(rec)

    def write_position(it, a):
        if len(a) != 2:
            err("writePosition", "سروو و موقعیت لازم است")
        rec = need_rec("writePosition", a[0],
                       ("servo",), "سروو")
        pos = scalar("writePosition", a[1], "position")
        if pos < 0 or pos > 1:
            err("writePosition",
                "موقعیت میان ۰ و ۱ باشد")
        rec["vals"]["Position"] = pos
        build_struct(rec)
        return no_out(it, sc(
            derived(rec)["PulseDuration"]))

    def read_position(it, a):
        if len(a) != 1:
            err("readPosition", "سروو لازم است")
        rec = need_rec("readPosition", a[0],
                       ("servo",), "سروو")
        return sc(rec["vals"]["Position"])

    def rotary_encoder(it, a):
        if len(a) not in (3, 4):
            err("rotaryEncoder",
                "برد و دو کانال و ppr لازم است")
        board = need_rec("rotaryEncoder", a[0],
                         ("arduino",), "برد آردوینو")
        cha, ka, ia = pin_parse("rotaryEncoder", a[1])
        chb, kb, ib = pin_parse("rotaryEncoder", a[2])
        check_pin("rotaryEncoder", board, cha, ka, ia)
        check_pin("rotaryEncoder", board, chb, kb, ib)
        if cha == chb:
            err("rotaryEncoder", "دو کانال جدا باشند")
        ppr = scalar("rotaryEncoder", a[3], "ppr") \
            if len(a) == 4 else 0.0
        if ppr < 0 or ppr != int(ppr):
            err("rotaryEncoder",
                "ppr صحیح نامنفی باشد")
        rec = make_obj("rotaryEncoder", {
            "ChannelA": cha, "ChannelB": chb,
            "PulsesPerRevolution": ppr, "Count": 0.0,
            "ElapsedTime": 1.0, "ShaftSpeed": 0.0},
            board_id=board["id"], base=0.0)
        return build_struct(rec)

    def reset_count(it, a):
        if len(a) not in (1, 2):
            err("resetCount", "انکودر لازم است")
        rec = need_rec("resetCount", a[0],
                       ("rotaryEncoder",), "انکودر")
        v = scalar("resetCount", a[1], "count") \
            if len(a) == 2 else 0.0
        rec["base"] = v
        rec["vals"]["Count"] = v
        build_struct(rec)
        return no_out(it, sc(v))

    def read_count(it, a):
        if len(a) != 1:
            err("readCount", "انکودر لازم است")
        rec = need_rec("readCount", a[0],
                       ("rotaryEncoder",), "انکودر")
        vals = rec["vals"]
        count = rec.get("base", 0.0)
        ppr = vals["PulsesPerRevolution"]
        if vals["ShaftSpeed"] and ppr > 0:
            count += vals["ShaftSpeed"] \
                * vals["ElapsedTime"] * 4 * ppr \
                / (2 * math.pi)
        return multi_out(it, [sc(count),
                              sc(vals["ElapsedTime"])])

    def read_speed(it, a):
        pid = rec_of(a[0], ("pidMotor",)) if a else None
        if pid is not None:
            if len(a) != 1:
                err("readSpeed", "موتور PID لازم است")
            return sc(pid["vals"]["Speed"])
        rec = rec_of(a[0], ("rotaryEncoder",)) if a \
            else None
        if rec is None:
            return ORIG["readSpeed"](it, a)
        if len(a) != 1:
            err("readSpeed", "انکودر لازم است")
        vals = rec["vals"]
        ppr = vals["PulsesPerRevolution"]
        if ppr <= 0:
            err("readSpeed", "ppr لازم است")
        elapsed = vals["ElapsedTime"]
        if elapsed <= 0:
            err("readSpeed", "ElapsedTime مثبت باشد")
        delta = vals["Count"] - rec.get("base", 0.0)
        return sc(delta / (4 * ppr) * 2 * math.pi
                  / elapsed + vals["ShaftSpeed"])

    def ultrasonic_fn(it, a):
        if len(a) < 2:
            err("ultrasonic",
                "برد و پین ماشه و پژواک لازم است")
        board = need_rec("ultrasonic", a[0],
                         ("arduino",), "برد آردوینو")
        trig, kt, it_ = pin_parse("ultrasonic", a[1])
        check_pin("ultrasonic", board, trig, kt, it_)
        rest = list(a[2:])
        echo = trig  # three-pin documented form
        if rest and text_of(rest[0]) is not None \
                and re.fullmatch(r"[DA]\d+",
                                 text_of(rest[0])):
            echo, ke, ie = pin_parse("ultrasonic",
                                     rest.pop(0))
            check_pin("ultrasonic", board, echo, ke, ie)
        vals = {"TriggerPin": trig, "EchoPin": echo,
                "EchoTime": 0.0, "SpeedOfSound": 343.0,
                "Temperature": 20.0,
                "Timeout": math.inf,
                "OutputFormat": "double"}
        for k, v in pairs("ultrasonic", rest).items():
            if k == "OutputFormat":
                fmt = text_arg("ultrasonic", v, k)
                if fmt not in ("double", "duration"):
                    err("ultrasonic",
                        f"OutputFormat ناشناخته: {fmt}")
                vals[k] = fmt
            elif k in ("Temperature", "Timeout",
                       "EchoTime"):
                vals[k] = scalar("ultrasonic", v, k)
            else:
                err("ultrasonic", f"ویژگی ناشناخته: {k}")
        rec = make_obj("ultrasonic", vals,
                       board_id=board["id"])
        return build_struct(rec)

    def read_distance(it, a):
        if len(a) != 1:
            err("readDistance",
                "حسگر اولتراسونیک لازم است")
        rec = need_rec("readDistance", a[0],
                       ("ultrasonic",), "اولتراسونیک")
        t = rec["vals"]["EchoTime"]
        if t < 0:
            err("readDistance", "EchoTime نامنفی باشد")
        if t == 0 or t > rec["vals"]["Timeout"]:
            return sc(math.inf)
        return sc(derived(rec)["SpeedOfSound"] * t / 2)

    def shift_register(it, a):
        if len(a) < 4:
            err("shiftRegister",
                "برد و مدل و پین‌ها لازم است")
        board = need_rec("shiftRegister", a[0],
                         ("arduino",), "برد آردوینو")
        model = text_arg("shiftRegister", a[1],
                         "model").upper()
        if model not in ("74HC165", "74HC595",
                         "74HC164"):
            err("shiftRegister", f"مدل ناشناخته: {model}")
        rest = list(a[2:])
        value = 0
        if len(rest) >= 2 and text_of(rest[-2]) == "Value":
            value = int(scalar("shiftRegister",
                               rest[-1], "Value"))
            rest = rest[:-2]
            if value < 0 or value > 255:
                err("shiftRegister",
                    "Value میان ۰ و ۲۵۵ باشد")
        pins = []
        for v in rest:
            pin, kind, idx = pin_parse("shiftRegister", v)
            check_pin("shiftRegister", board, pin,
                      kind, idx)
            pins.append(pin)
        if not 2 <= len(pins) <= 4:
            err("shiftRegister",
                "دو تا چهار پین لازم است")
        rec = make_obj("shiftRegister", {
            "Model": model, "Pins": CellArray([pins]),
            "Value": float(value),
            "Bits": np.zeros((1, 8)), "NumBits": 8.0},
            board_id=board["id"])
        return build_struct(rec)

    def addon_fn(it, a):
        if len(a) != 2:
            err("addon", "برد و نام کتابخانه لازم است")
        board = need_rec("addon", a[0], ("arduino",),
                         "برد آردوینو")
        lib = text_arg("addon", a[1], "library")
        if lib not in LIBRARIES:
            err("addon", f"کتابخانهٔ ناشناخته: {lib}")
        addr = 0x60 if lib == "Adafruit/MotorShieldV2" \
            else 0
        rec = make_obj("addon", {
            "Library": lib, "I2CAddress": float(addr)},
            board_id=board["id"])
        register_i2c(rec, addr)
        return build_struct(rec)

    def shield_of(name, v):
        return need_rec(name, v, ("addon", "motorCarrier"),
                        "شیلد یا کریر")

    def dcmotor_fn(it, a):
        if len(a) < 2:
            err("dcmotor", "شیلد و شمارهٔ موتور لازم است")
        shield = shield_of("dcmotor", a[0])
        motor = scalar("dcmotor", a[1], "motornum")
        if motor != int(motor) or not 1 <= motor <= 4:
            err("dcmotor",
                "شمارهٔ موتور میان ۱ و ۴ باشد")
        speed = 0.0
        for k, v in pairs("dcmotor", a[2:]).items():
            if k == "Speed":
                speed = scalar("dcmotor", v, k)
            else:
                err("dcmotor", f"ویژگی ناشناخته: {k}")
        if speed < -1 or speed > 1:
            err("dcmotor", "Speed میان ‎-۱ و ۱ باشد")
        rec = make_obj("dcmotor", {
            "MotorNumber": motor, "Speed": speed,
            "PWMValue": 0.0, "Direction": 0.0,
            "Running": 0.0},
            board_id=shield.get("board_id"))
        return build_struct(rec)

    def stepper_fn(it, a):
        if len(a) < 3:
            err("stepper",
                "شیلد و شماره و گام بر دور لازم است")
        shield = shield_of("stepper", a[0])
        motor = scalar("stepper", a[1], "motornum")
        if motor != int(motor) or not 1 <= motor <= 2:
            err("stepper", "شمارهٔ موتور ۱ یا ۲ باشد")
        sprev = scalar("stepper", a[2], "sprev")
        if sprev != int(sprev) \
                or not 1 <= sprev <= 32767:
            err("stepper",
                "sprev صحیح میان ۱ و ۳۲۷۶۷ باشد")
        rpm, step_type = 10.0, "Single"
        for k, v in pairs("stepper", a[3:]).items():
            if k == "RPM":
                rpm = scalar("stepper", v, k)
            elif k == "StepType":
                step_type = text_arg("stepper", v, k)
                if step_type not in ("Single", "Double",
                                     "Interleave",
                                     "Microstep"):
                    err("stepper",
                        f"StepType ناشناخته: {step_type}")
            else:
                err("stepper", f"ویژگی ناشناخته: {k}")
        if rpm < 0 or rpm > 32767:
            err("stepper", "RPM میان ۰ و ۳۲۷۶۷ باشد")
        rec = make_obj("stepper", {
            "MotorNumber": motor,
            "StepsPerRevolution": sprev, "RPM": rpm,
            "StepType": step_type, "StepAngle": 0.0,
            "StepPeriod": 0.0, "Position": 0.0,
            "Angle": 0.0, "Released": 0.0},
            board_id=shield.get("board_id"))
        return build_struct(rec)

    def motor_carrier(it, a):
        if len(a) != 1:
            err("motorCarrier", "برد لازم است")
        board = need_rec("motorCarrier", a[0],
                         ("arduino",), "برد آردوینو")
        rec = make_obj("motorCarrier", {
            "NumDCMotors": 4.0, "NumServos": 2.0,
            "NumEncoders": 2.0}, board_id=board["id"])
        return build_struct(rec)

    def pid_motor(it, a):
        if len(a) < 2:
            err("pidMotor", "کریر و کانال لازم است")
        carrier = need_rec("pidMotor", a[0],
                           ("motorCarrier",), "کریر")
        channel = scalar("pidMotor", a[1], "channel")
        if channel != int(channel) \
                or not 1 <= channel <= 4:
            err("pidMotor", "کانال میان ۱ و ۴ باشد")
        vals = {"Channel": channel, "Kp": 0.0,
                "Ki": 0.0, "Kd": 0.0, "Speed": 0.0,
                "AngularPosition": 0.0}
        for k, v in pairs("pidMotor", a[2:]).items():
            if k in vals and k != "Channel":
                vals[k] = scalar("pidMotor", v, k)
            else:
                err("pidMotor", f"ویژگی ناشناخته: {k}")
        rec = make_obj("pidMotor", vals,
                       board_id=carrier.get("board_id"))
        return build_struct(rec)

    def write_speed(it, a):
        if len(a) != 2:
            err("writeSpeed", "موتور PID و سرعت لازم است")
        rec = need_rec("writeSpeed", a[0],
                       ("pidMotor",), "موتور PID")
        speed = scalar("writeSpeed", a[1], "speed")
        rec["vals"]["Speed"] = speed
        build_struct(rec)
        return no_out(it, sc(speed))

    def write_angular_position(it, a):
        if len(a) != 2:
            err("writeAngularPosition",
                "موتور PID و زاویه لازم است")
        rec = need_rec("writeAngularPosition", a[0],
                       ("pidMotor",), "موتور PID")
        angle = scalar("writeAngularPosition", a[1],
                       "angle")
        rec["vals"]["AngularPosition"] += angle
        build_struct(rec)
        return no_out(it, sc(
            rec["vals"]["AngularPosition"]))

    def read_angular_position(it, a):
        if len(a) != 1:
            err("readAngularPosition",
                "موتور PID لازم است")
        rec = need_rec("readAngularPosition", a[0],
                       ("pidMotor",), "موتور PID")
        return sc(rec["vals"]["AngularPosition"])

    def list_libraries(it, a):
        if a:
            err("listArduinoLibraries",
                "ورودی لازم نیست")
        return CellArray([[lib] for lib in LIBRARIES])

    def arduino_setup(it, a):
        if a:
            err("arduinosetup", "ورودی لازم نیست")
        fields = ["Type", "Simulated", "Libraries",
                  "Boards"]
        return StructArray(fields, [[{
            "Type": "arduinosetup", "Simulated": sc(1),
            "Libraries": CellArray(
                [[lib] for lib in LIBRARIES]),
            "Boards": CellArray(
                [[b] for b in BOARDS])}]])

    # ---------- I2C device ----------
    def parse_address(name, v):
        t = text_of(v)
        if t is not None:
            try:
                addr = int(t, 16) if t.lower().startswith(
                    "0x") else int(t)
            except ValueError:
                err(name, f"نشانی I2C ناشناخته: {t}")
        else:
            addr = int(scalar(name, v, "I2CAddress"))
        if not 0 <= addr <= 127:
            err(name, "نشانی I2C هفت‌بیتی باشد")
        return addr

    def device_fn(it, a):
        board = rec_of(a[0], ("arduino",)) if a else None
        if board is None:
            return ORIG["device"](it, a)
        opts = pairs("device", a[1:])
        if "I2CAddress" not in opts:
            err("device",
                "I2CAddress برای دستگاه I2C اجباری است")
        addr = parse_address("device",
                             opts.pop("I2CAddress"))
        bus = scalar("device", opts.pop("Bus", sc(0)),
                     "Bus")
        if bus not in BOARDS[board["vals"]["Board"]][3]:
            err("device", f"گذرگاه {bus:g} نیست")
        bit_rate = scalar("device",
                          opts.pop("BitRate",
                                   sc(100000)),
                          "BitRate")
        if bit_rate <= 0:
            err("device", "BitRate مثبت باشد")
        if opts:
            err("device", "ویژگی ناشناخته: "
                + ", ".join(opts))
        rec = make_obj("device", {
            "Interface": "I2C",
            "I2CAddress": float(addr), "Bus": bus,
            "BitRate": bit_rate,
            "Registers": np.zeros((1, 256)),
            "Buffer": np.zeros((1, 0)),
            "Released": 0.0}, board_id=board["id"])
        register_i2c(rec, addr)
        return build_struct(rec)

    PRECISION = {"uint8": (">B", 1), "int8": (">b", 1),
                 "uint16": (">H", 2), "int16": (">h", 2),
                 "uint32": (">I", 4), "int32": (">i", 4),
                 "single": (">f", 4), "double": (">d", 8)}

    def byte_data(name, v):
        t = text_of(v)
        if t is not None:
            return [ord(c) & 0xFF for c in t]
        data = vec(name, v, "data").ravel()
        if np.any(data != np.floor(data)) or np.any(
                (data < 0) | (data > 255)):
            err(name, "داده بایت‌های میان ۰ و ۲۵۵ باشد")
        return [int(x) for x in data]

    def encode_data(name, v, precision):
        fmt, _size = PRECISION[precision]
        vals = vec(name, v, "data").ravel()
        out = []
        for x in vals:
            try:
                out.extend(_struct.pack(fmt, float(x)
                                        if fmt in (">f",
                                                   ">d")
                                        else int(x)))
            except (_struct.error, OverflowError):
                err(name, f"داده در {precision} نمی‌گنجد")
        return out

    def decode_data(raw, precision):
        fmt, size = PRECISION[precision]
        out = []
        for i in range(0, len(raw) - size + 1, size):
            out.append(_struct.unpack(
                fmt, bytes(raw[i:i + size]))[0])
        return np.array([out], dtype=float)

    def write_register(it, a):
        if len(a) not in (3, 4):
            err("writeRegister",
                "دستگاه و رجیستر و داده لازم است")
        rec = need_rec("writeRegister", a[0],
                       ("device",), "دستگاه I2C")
        reg = int(scalar("writeRegister", a[1],
                         "register"))
        if not 0 <= reg <= 255:
            err("writeRegister",
                "رجیستر میان ۰ و ۲۵۵ باشد")
        if len(a) == 4:
            precision = text_arg("writeRegister", a[3],
                                 "precision")
            if precision not in PRECISION:
                err("writeRegister",
                    f"precision ناشناخته: {precision}")
            data = encode_data("writeRegister", a[2],
                               precision)
        else:
            data = byte_data("writeRegister", a[2])
        regs = np.asarray(rec["vals"]["Registers"],
                          dtype=float).ravel().copy()
        for i, b in enumerate(data):
            regs[(reg + i) % 256] = b
        rec["vals"]["Registers"] = regs.reshape(1, -1)
        build_struct(rec)
        return no_out(it, sc(len(data)))

    def read_register(it, a):
        if len(a) not in (2, 3):
            err("readRegister",
                "دستگاه و رجیستر لازم است")
        rec = need_rec("readRegister", a[0],
                       ("device",), "دستگاه I2C")
        reg = int(scalar("readRegister", a[1],
                         "register"))
        if not 0 <= reg <= 255:
            err("readRegister",
                "رجیستر میان ۰ و ۲۵۵ باشد")
        regs = np.asarray(rec["vals"]["Registers"],
                          dtype=float).ravel()
        if len(a) == 3 and text_of(a[2]) is not None:
            precision = text_of(a[2])
            if precision not in PRECISION:
                err("readRegister",
                    f"precision ناشناخته: {precision}")
            size = PRECISION[precision][1]
            raw = [int(regs[(reg + i) % 256])
                   for i in range(size)]
            return decode_data(raw, precision)
        n = int(scalar("readRegister", a[2], "numBytes")) \
            if len(a) == 3 else 1
        if n < 1:
            err("readRegister", "numBytes مثبت باشد")
        return np.array(
            [[regs[(reg + i) % 256] for i in range(n)]],
            dtype=float)

    # ---------- sensors ----------
    def sensor_fn(kind):
        def fn(it, a):
            if not a:
                err(kind, "برد آردوینو لازم است")
            board = need_rec(kind, a[0], ("arduino",),
                             "برد آردوینو")
            vals = {"I2CAddress": np.array(
                        [[0x6A, 0x1C]], dtype=float)
                    if kind == "lsm9ds1" else 0.0,
                    "Bus": 0.0, "SamplesPerRead": 1.0,
                    "Running": 1.0, "Released": 0.0}
            for p in PROPS[kind]:
                if p.startswith("Simulated"):
                    vals[p] = np.zeros(
                        (1, 4 if p ==
                         "SimulatedOrientation" else 3)) \
                        if p in ("SimulatedAcceleration",
                                 "SimulatedAngularVelocity",
                                 "SimulatedMagneticField",
                                 "SimulatedOrientation") \
                        else 0.0
            if kind == "bno055":
                vals["SimulatedOrientation"] = np.array(
                    [[1.0, 0, 0, 0]])
            for k, v in pairs(kind, a[1:]).items():
                if k == "I2CAddress":
                    if isinstance(v, CellArray):
                        vals[k] = np.array(
                            [[parse_address(kind, c)
                              for row in v.data
                              for c in row]], dtype=float)
                    elif text_of(v) is not None:
                        vals[k] = float(
                            parse_address(kind, v))
                    else:
                        vals[k] = vec(kind, v, k)
                elif k in ("Bus", "SamplesPerRead"):
                    vals[k] = scalar(kind, v, k)
                elif k in vals:
                    vals[k] = vec(kind, v, k) \
                        if isinstance(vals[k],
                                      np.ndarray) \
                        else scalar(kind, v, k)
                else:
                    err(kind, f"ویژگی ناشناخته: {k}")
            if vals["Bus"] not in BOARDS[
                    board["vals"]["Board"]][3]:
                err(kind, f"گذرگاه {vals['Bus']:g} نیست")
            if vals["SamplesPerRead"] < 1:
                err(kind, "SamplesPerRead مثبت باشد")
            rec = make_obj(kind, vals,
                           board_id=board["id"])
            register_i2c(rec, vals["I2CAddress"])
            return build_struct(rec)
        return fn

    def sensor_read(name, kinds, prop, normalize=False):
        def fn(it, a):
            if len(a) != 1:
                err(name, "حسگر لازم است")
            rec = need_rec(name, a[0], kinds, "حسگر")
            v = rec["vals"][prop]
            if isinstance(v, np.ndarray):
                out = np.asarray(v, dtype=float).reshape(
                    1, -1).copy()
                if normalize:
                    norm = np.linalg.norm(out)
                    if norm == 0:
                        err(name,
                            "جهت شبیه‌سازی صفر است")
                    out = out / norm
                return out
            return sc(v)
        return fn

    # ---------- generic Arduino verbs ----------
    def bits_of(name, v):
        t = text_of(v)
        if t is not None:
            if not t or any(c not in "01" for c in t):
                err(name, "دادهٔ دودویی لازم است")
            return [int(c) for c in t]
        data = vec(name, v, "data").ravel()
        if data.size == 1 and data[0] > 1:
            value = int(data[0])
            if value < 0 or value > 255 or \
                    value != data[0]:
                err(name, "بایت میان ۰ و ۲۵۵ باشد")
            return [(value >> (7 - i)) & 1
                    for i in range(8)]
        if data.size > 8 or np.any(
                ~np.isin(data, [0, 1])):
            err(name, "بیت‌های ۰ و ۱ لازم است")
        return [int(x) for x in data]

    def write749(it, a):
        rec = rec_of(a[0], ("shiftRegister", "device")) \
            if a else None
        if rec is None:
            return ORIG["write"](it, a)
        if len(a) != 2:
            err("write", "شیء و داده لازم است")
        if rec["kind"] == "shiftRegister":
            bits = bits_of("write", a[1])
            value = 0
            for b in bits:
                value = value * 2 + b
            rec["vals"]["Value"] = float(value)
            build_struct(rec)
            return no_out(it, sc(value))
        data = byte_data("write", a[1])
        rec["vals"]["Buffer"] = np.array(
            [data], dtype=float)
        build_struct(rec)
        return no_out(it, sc(len(data)))

    def read749(it, a):
        rec = rec_of(a[0], ("shiftRegister", "device")
                     + SENSORS) if a else None
        if rec is None:
            return ORIG["read"](it, a)
        kind = rec["kind"]
        if kind == "shiftRegister":
            if rec["vals"]["Model"] == "74HC595":
                err("read",
                    "read برای 74HC595 پشتیبانی نمی‌شود")
            return derived(rec)["Bits"].copy()
        if kind == "device":
            n = int(scalar("read", a[1], "numBytes")) \
                if len(a) >= 2 else 1
            if n < 1:
                err("read", "numBytes مثبت باشد")
            buf = np.asarray(rec["vals"]["Buffer"],
                             dtype=float).ravel()
            out = np.zeros(n)
            out[:min(n, buf.size)] = buf[:n]
            return out.reshape(1, -1)
        # sensor read: struct of simulated fields
        # (labelled guess for the timetable shape)
        fields, vals = [], {}
        for p in PROPS[kind]:
            if p.startswith("Simulated"):
                name = p[len("Simulated"):]
                fields.append(name)
                v = rec["vals"][p]
                vals[name] = np.asarray(
                    v, dtype=float).reshape(1, -1) \
                    if isinstance(v, np.ndarray) \
                    else sc(v)
        return StructArray(fields, [[vals]])

    def reset749(it, a):
        rec = rec_of(a[0], ("shiftRegister",)) if a \
            else None
        if rec is None:
            return ORIG["reset"](it, a)
        rec["vals"]["Value"] = 0.0
        build_struct(rec)
        return no_out(it, sc(0))

    def start749(it, a):
        rec = rec_of(a[0], ("dcmotor",)) if a else None
        if rec is None:
            return ORIG["start"](it, a)
        rec["vals"]["Running"] = 1.0
        build_struct(rec)
        return no_out(it, sc(1))

    def stop749(it, a):
        rec = rec_of(a[0], ("dcmotor",) + SENSORS) \
            if a else None
        if rec is None:
            return ORIG["stop"](it, a)
        rec["vals"]["Running"] = 0.0
        build_struct(rec)
        return no_out(it, sc(0))

    def move749(it, a):
        rec = rec_of(a[0], ("stepper",)) if a else None
        if rec is None:
            return ORIG["move"](it, a)
        if len(a) != 2:
            err("move", "استپر و شمار گام لازم است")
        steps = scalar("move", a[1], "steps")
        if steps != int(steps):
            err("move", "شمار گام صحیح باشد")
        rec["vals"]["Position"] += steps
        rec["vals"]["Released"] = 0.0
        build_struct(rec)
        return no_out(it, sc(derived(rec)["Angle"]))

    def release749(it, a):
        rec = rec_of(a[0], ("stepper", "device",
                            "pidMotor") + SENSORS) \
            if a else None
        if rec is None:
            return ORIG["release"](it, a)
        if "Released" in rec["vals"]:
            rec["vals"]["Released"] = 1.0
        if "Running" in rec["vals"]:
            rec["vals"]["Running"] = 0.0
        build_struct(rec)
        return no_out(it, sc(1))

    def flush749(it, a):
        rec = rec_of(a[0], ("device",) + SENSORS) \
            if a else None
        if rec is None:
            return ORIG["flush"](it, a)
        if rec["kind"] == "device":
            rec["vals"]["Buffer"] = np.zeros((1, 0))
            build_struct(rec)
        return no_out(it, sc(1))

    def device_or_orig(it, a):
        return device_fn(it, a)

    # ---------- generic object protocol ----------
    def class749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return rec_of(a[0])["kind"]
        return ORIG["class"](it, a)

    def isa749(it, a):
        if len(a) == 2 and rec_of(a[0]) is not None:
            t = text_of(a[1])
            if t is not None:
                return lg(t in (rec_of(a[0])["kind"],
                                "handle"))
        return ORIG["isa"](it, a)

    def isobject749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            names = PROPS[rec_of(a[0])["kind"]]
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def methods749(it, a):
        if a and rec_of(a[0]) is not None:
            names = list(METHODS.get(
                rec_of(a[0])["kind"], ()))
            return CellArray([[n] for n in names])
        return ORIG["methods"](it, a)

    def get749(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            obj = build_struct(rec)
            if len(a) == 1:
                fields = PROPS[rec["kind"]]
                return StructArray(fields, [[{
                    k: obj.data[0][0][k]
                    for k in fields}]])
            t = text_arg("get", a[1], "نام ویژگی")
            if t not in PROPS[rec["kind"]]:
                err("get", f"ویژگی ناشناخته: {t}")
            return obj.data[0][0][t]
        return ORIG["get"](it, a)

    def apply_prop(name, rec, prop, v):
        kind, vals = rec["kind"], rec["vals"]
        if prop == "Bits":
            bits = vec(name, v, prop).ravel()
            if bits.size != 8 or np.any(
                    ~np.isin(bits, [0, 1])):
                err(name, "Bits هشت بیت ۰ و ۱ باشد")
            vals["Value"] = float(sum(
                int(b) << (7 - i)
                for i, b in enumerate(bits)))
            return
        if prop in TEXT_PROPS:
            vals[prop] = text_arg(name, v, prop)
            return
        if isinstance(vals.get(prop), np.ndarray):
            a = np.asarray(as_array(v), dtype=float) \
                if text_of(v) is None else None
            if a is None or a.size == 0 or not np.all(
                    np.isfinite(a)):
                err(name, f"{prop} ماتریس متناهی باشد")
            vals[prop] = a.copy()
            return
        x = scalar(name, v, prop)
        if prop == "Speed" and kind == "dcmotor" \
                and not -1 <= x <= 1:
            err(name, "Speed میان ‎-۱ و ۱ باشد")
        if prop == "Value" and not 0 <= x <= 255:
            err(name, "Value میان ۰ و ۲۵۵ باشد")
        if prop in ("MinPulseDuration",
                    "MaxPulseDuration") and x <= 0:
            err(name, f"{prop} مثبت باشد")
        if prop == "AnalogReferenceVoltage" and x <= 0:
            err(name, f"{prop} مثبت باشد")
        if prop == "RPM" and not 0 <= x <= 32767:
            err(name, "RPM میان ۰ و ۳۲۷۶۷ باشد")
        vals[prop] = x
        if kind == "servo" and vals[
                "MaxPulseDuration"] <= vals[
                "MinPulseDuration"]:
            err(name, "کران‌های پالس نامعتبر است")

    def set749(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            if len(a) == 1:
                names = sorted(WRITABLE[rec["kind"]])
                return CellArray([[n] for n in names])
            for k, v in pairs("set", a[1:]).items():
                if k not in WRITABLE[rec["kind"]]:
                    err("set",
                        f"ویژگی '{k}' نوشتنی نیست")
                apply_prop("set", rec, k, v)
            return build_struct(rec)
        return ORIG["set"](it, a)

    def isvalid749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            return lg(not rec_of(a[0]).get("deleted"))
        return ORIG["isvalid"](it, a)

    def eq749(it, a):
        if len(a) == 2 and (rec_of(a[0]) is not None
                            or rec_of(a[1]) is not None):
            return lg(rec_of(a[0]) is not None
                      and rec_of(a[1]) is not None
                      and id_of(a[0]) == id_of(a[1]))
        return ORIG["eq"](it, a)

    def ne749(it, a):
        if len(a) == 2 and (rec_of(a[0]) is not None
                            or rec_of(a[1]) is not None):
            return lg(not (rec_of(a[0]) is not None
                           and rec_of(a[1]) is not None
                           and id_of(a[0]) == id_of(a[1])))
        return ORIG["ne"](it, a)

    def delete749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            rec_of(a[0])["deleted"] = True
            return empty()
        return ORIG["delete"](it, a)

    def copyobj749(it, a):
        if len(a) == 1 and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            out = make_obj(
                rec["kind"],
                snapshot(rec["vals"]),
                board_id=rec.get("board_id"),
                base=rec.get("base", 0.0))
            out["state"] = copy.deepcopy(rec["state"])
            return build_struct(out)
        return ORIG["copyobj"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        rec = rec_of(value)
        if rec is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec["struct"] = value
        sync_from_struct(rec)
        if prop in METHODS.get(rec["kind"], ()):
            err(rec["kind"],
                f"روش '{prop}' فقط‌خواندنی است")
        if prop in WRITABLE[rec["kind"]]:
            apply_prop(rec["kind"], rec, prop, val)
            build_struct(rec, value)
            return value
        if prop in PROPS[rec["kind"]]:
            err(rec["kind"],
                f"ویژگی '{prop}' فقط‌خواندنی است")
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    def binop_hook(op, x, y):
        rx, ry = rec_of(x), rec_of(y)
        if op in ("==", "~=") and rx is not None \
                and ry is not None:
            same = id_of(x) == id_of(y)
            return lg(same if op == "==" else not same)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook

    # ---------- registration ----------
    NEW = {
        "readRegister": read_register,
        "writeRegister": write_register,
        "writeSpeed": write_speed,
        "readAngularPosition": read_angular_position,
        "writeAngularPosition": write_angular_position,
        "lsm9ds1": sensor_fn("lsm9ds1"),
        "bno055": sensor_fn("bno055"),
        "apds9960": sensor_fn("apds9960"),
        "hts221": sensor_fn("hts221"),
        "lps22hb": sensor_fn("lps22hb"),
        "readAcceleration": sensor_read(
            "readAcceleration", IMU,
            "SimulatedAcceleration"),
        "readAngularVelocity": sensor_read(
            "readAngularVelocity", IMU,
            "SimulatedAngularVelocity"),
        "readMagneticField": sensor_read(
            "readMagneticField", IMU,
            "SimulatedMagneticField"),
        "readOrientation": sensor_read(
            "readOrientation", ("bno055",),
            "SimulatedOrientation", normalize=True),
        "readTemperature": sensor_read(
            "readTemperature", ("hts221", "lps22hb"),
            "SimulatedTemperature"),
        "readHumidity": sensor_read(
            "readHumidity", ("hts221",),
            "SimulatedHumidity"),
        "readPressure": sensor_read(
            "readPressure", ("lps22hb",),
            "SimulatedPressure"),
        "readProximity": sensor_read(
            "readProximity", ("apds9960",),
            "SimulatedProximity"),
    }
    HELP_NEW = {
        "readRegister": (
            "data = readRegister(dev,reg,numBytes) یا "
            "readRegister(dev,reg,precision)\n"
            "خواندن رجیستر دستگاه I2C شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); d=device(a,'I2CAddress',"
            "'0x60'); writeRegister(d,1,[7 8]);"
            " s=readRegister(d,1,2); s=s(2);"),
        "writeRegister": (
            "writeRegister(dev,reg,data) یا با precision\n"
            "نوشتن رجیستر دستگاه I2C شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); d=device(a,'I2CAddress',"
            "'0x60'); writeRegister(d,1,[7 8]);"
            " s=readRegister(d,2,1);"),
        "writeSpeed": (
            "writeSpeed(pid,speed)\n"
            "سرعت هدف موتور PID کریر (RPM، حدس "
            "برچسب‌خورده)؛ حلقهٔ بسته ایده‌آل است.\n"
            "مثال: a=arduino(); mc=motorCarrier(a);"
            " p=pidMotor(mc,1); writeSpeed(p,120);"
            " s=readSpeed(p);"),
        "readAngularPosition": (
            "angle = readAngularPosition(pid)\n"
            "موقعیت زاویه‌ای موتور PID (درجه، حدس).\n"
            "مثال: a=arduino(); mc=motorCarrier(a);"
            " p=pidMotor(mc,1);"
            " writeAngularPosition(p,90);"
            " s=readAngularPosition(p);"),
        "writeAngularPosition": (
            "writeAngularPosition(pid,angle)\n"
            "چرخاندن موتور PID به اندازهٔ زاویه (درجه، "
            "حدس برچسب‌خورده).\n"
            "مثال: a=arduino(); mc=motorCarrier(a);"
            " p=pidMotor(mc,1);"
            " writeAngularPosition(p,90);"
            " s=readAngularPosition(p);"),
        "lsm9ds1": (
            "imu = lsm9ds1(a)\n"
            "حسگر IMU نه‌محورهٔ شبیه‌سازی‌شده روی I2C؛ "
            "داده از میدان‌های Simulated* می‌آید.\n"
            "مثال: a=arduino(); imu=lsm9ds1(a);"
            " s=imu.Bus;"),
        "bno055": (
            "imu = bno055(a)\n"
            "حسگر IMU شبیه‌سازی‌شده با جهت‌گیری؛ داده از "
            "میدان‌های Simulated* می‌آید.\n"
            "مثال: a=arduino(); imu=bno055(a);"
            " s=readOrientation(imu); s=s(1);"),
        "apds9960": (
            "sensor = apds9960(a)\n"
            "حسگر مجاورت شبیه‌سازی‌شده روی I2C.\n"
            "مثال: a=arduino(); ap=apds9960(a);"
            " ap.SimulatedProximity=42;"
            " s=readProximity(ap);"),
        "hts221": (
            "sensor = hts221(a)\n"
            "حسگر دما و رطوبت شبیه‌سازی‌شده روی I2C.\n"
            "مثال: a=arduino(); h=hts221(a);"
            " h.SimulatedHumidity=55;"
            " s=readHumidity(h);"),
        "lps22hb": (
            "sensor = lps22hb(a)\n"
            "حسگر دما و فشار شبیه‌سازی‌شده روی I2C.\n"
            "مثال: a=arduino(); l=lps22hb(a);"
            " l.SimulatedPressure=1013;"
            " s=readPressure(l);"),
        "readAcceleration": (
            "accel = readAcceleration(imu)\n"
            "شتاب سه‌محورهٔ شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); imu=lsm9ds1(a);"
            " imu.SimulatedAcceleration=[0 0 9.8];"
            " s=readAcceleration(imu); s=s(3);"),
        "readAngularVelocity": (
            "gyro = readAngularVelocity(imu)\n"
            "سرعت زاویه‌ای سه‌محورهٔ شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); imu=lsm9ds1(a);"
            " imu.SimulatedAngularVelocity=[1 2 3];"
            " s=readAngularVelocity(imu); s=s(2);"),
        "readMagneticField": (
            "mag = readMagneticField(imu)\n"
            "میدان مغناطیسی سه‌محورهٔ شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); imu=bno055(a);"
            " imu.SimulatedMagneticField=[4 5 6];"
            " s=readMagneticField(imu); s=s(3);"),
        "readOrientation": (
            "q = readOrientation(imu)\n"
            "کواترنیون جهت‌گیری نرمال‌شدهٔ BNO055 "
            "شبیه‌سازی‌شده.\n"
            "مثال: a=arduino(); imu=bno055(a);"
            " s=readOrientation(imu); s=s(1);"),
        "readTemperature": (
            "t = readTemperature(sensor)\n"
            "دمای شبیه‌سازی‌شدهٔ حسگر محیطی.\n"
            "مثال: a=arduino(); h=hts221(a);"
            " h.SimulatedTemperature=25;"
            " s=readTemperature(h);"),
        "readHumidity": (
            "h = readHumidity(sensor)\n"
            "رطوبت نسبی شبیه‌سازی‌شدهٔ HTS221.\n"
            "مثال: a=arduino(); h=hts221(a);"
            " h.SimulatedHumidity=55;"
            " s=readHumidity(h);"),
        "readPressure": (
            "p = readPressure(sensor)\n"
            "فشار شبیه‌سازی‌شدهٔ LPS22HB.\n"
            "مثال: a=arduino(); l=lps22hb(a);"
            " l.SimulatedPressure=1013;"
            " s=readPressure(l);"),
        "readProximity": (
            "p = readProximity(sensor)\n"
            "مجاورت شبیه‌سازی‌شدهٔ APDS9960.\n"
            "مثال: a=arduino(); ap=apds9960(a);"
            " ap.SimulatedProximity=42;"
            " s=readProximity(ap);"),
    }
    OVERRIDES = {
        "arduino": arduino_fn,
        "configurePin": configure_pin,
        "readDigitalPin": read_digital,
        "writeDigitalPin": write_digital,
        "readVoltage": read_voltage,
        "writePWMDutyCycle": write_pwm_duty,
        "writePWMVoltage": write_pwm_voltage,
        "playTone": play_tone,
        "scanI2CBus": scan_i2c,
        "servo": servo_fn,
        "writePosition": write_position,
        "readPosition": read_position,
        "rotaryEncoder": rotary_encoder,
        "readCount": read_count,
        "readSpeed": read_speed,
        "resetCount": reset_count,
        "ultrasonic": ultrasonic_fn,
        "readDistance": read_distance,
        "shiftRegister": shift_register,
        "addon": addon_fn,
        "dcmotor": dcmotor_fn,
        "stepper": stepper_fn,
        "motorCarrier": motor_carrier,
        "pidMotor": pid_motor,
        "listArduinoLibraries": list_libraries,
        "arduinosetup": arduino_setup,
        "device": device_or_orig,
        "read": read749, "write": write749,
        "reset": reset749, "start": start749,
        "stop": stop749, "move": move749,
        "release": release749, "flush": flush749,
        "class": class749, "isa": isa749,
        "isobject": isobject749,
        "properties": properties749,
        "methods": methods749, "get": get749,
        "set": set749, "isvalid": isvalid749,
        "eq": eq749, "ne": ne749,
        "delete": delete749, "copyobj": copyobj749,
    }
    ARITY_FIX = {
        "device": (-1, 1),
        "writeDigitalPin": (3, 0),
        "writePWMDutyCycle": (3, 0),
        "writePWMVoltage": (3, 0),
        "playTone": (-1, 0),
        "writePosition": (2, 0),
        "resetCount": (-1, 0),
        "writeSpeed": (2, 0),
        "writeAngularPosition": (2, 0),
        "writeRegister": (-1, 0),
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        out[nm] = (fn, ORIG_HELP[nm],
                   ARITY_FIX.get(nm, ORIG_ARITY[nm]),
                   ORIG_CAT.get(nm, cat))
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm],
                   ARITY_FIX.get(nm, (-1, 1)), cat)
    return out
