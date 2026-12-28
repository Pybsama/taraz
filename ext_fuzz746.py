"""گام ۷۴۶ — هستهٔ MATLAB Support Package for Arduino
Hardware (لاین ۲).

نامزدها سنجیده شدند: DSP System Toolbox APIاش سراسر
نقطه‌دار است (dsp.*) و نام سادهٔ مستند غایبش کمتر از
بیست است و Datafeed و Trading و ThingSpeak نام سادهٔ
غایبشان به‌ترتیب حدود ۱۱ و ۹ و ۱۱ است و به دادهٔ بیرونی
و ابر وابسته‌اند و Stateflow و Simulink PLC Coder و
HDL Verifier و Motor Control Blockset و Powertrain
Blockset نام سادهٔ مستند غایبشان کمتر از بیست است
(sf و plcsetup و filProgramFPGA و mcb و autolib) و
Spreadsheet Link هجده نام ML* دارد و به Excel و COM
وابسته است و MATLAB Report Generator APIاش نقطه‌دار
است (mlreportgen.*)؛ هر هشت رد شدند و بستهٔ پشتیبانی
آردوینو برگزیده شد که در هیچ فاز پیشین فازینگ نشده بود:
۲۶ نام سادهٔ مستند غایب پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۹۵۴
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۲۶ است). قراردادها از صفحه‌های رسمی MathWorks
خوانده شد: arduino('COM4','Uno') با AvailablePins
‏{'D2-D13','A0-A5'} و AvailablePWMPins
‏{'D3','D5-D6','D9-D11'} و AvailableAnalogPins
‏{'A0-A5'} و AvailableI2CBusIDs ‏[0] و Libraries
‏{'I2C','RotaryEncoder','SPI','Servo','ShiftRegister',
'Ultrasonic'} و servo با MinPulseDuration پیش‌فرض
‏5.44e-4 و MaxPulseDuration پیش‌فرض 2.4e-3 و
writePosition میان ۰ و ۱ و rotaryEncoder(a,'D2','D3',ppr)
با readCount و readSpeed و resetCount و
shiftRegister با مدل‌های 74HC165 و 74HC595 و 74HC164 و
stepper(shield,1,200) با StepsPerRevolution و RPM و
StepType پیش‌فرض 'Single' و listArduinoLibraries با
نه کتابخانهٔ مثال مستند. موتور واقعی آردوینو نیست:
برد شبیه‌سازی‌شدهٔ struct با هستهٔ تحلیلی رفتاری است
(کوانتش ADC ده‌بیتی Uno و دوازده‌بیتی Due و PWM
هشت‌بیتی، پالس سروو خطی میان دو کران، سرعت انکودر
X4 از شمارش و زمان شبیه‌سازی، فاصلهٔ اولتراسونیک از
زمان پژواک با سرعت صوت ۳۴۳، زاویه و دورهٔ گام استپر،
بیت‌های MSB-first رجیستر شیفت) و هیچ سخت‌افزاری در
کار نیست؛ مرزها در fuzz746-fa.md با D1 تا D8 ثبت است
و عددی ساخته نشد. نام‌های موجود device و read و
write و reset و start و stop و move و release از آنِ
جعبه‌ابزارهای دیگرند و override نشدند. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.
"""

import math
import re

LIBRARIES = ["Adafruit/BNO055", "Adafruit/MotorShieldV2",
             "I2C", "RotaryEncoder", "SPI", "Serial",
             "Servo", "ShiftRegister", "Ultrasonic"]
BOARDS = {
    # board: (digital hi, analog hi, pwm pins, i2c buses,
    #         vref, adc bits)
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


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Arduino"

    S = {"next_id": 1, "boards": {}, "servos": {},
         "encoders": {}}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def sc(x):
        return np.array([[float(x)]])

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def scalar(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        return float(a.ravel()[0])

    def text(name, v, what):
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

    def fields_of(name, v, types=None):
        if not (isinstance(v, StructArray) and v.size == 1
                and "Type" in v.fields):
            err(name, "شیء آردوینو لازم است")
        d = v.data[0][0]
        if types and d["Type"] not in types:
            err(name, f"نوع {d['Type']} اینجا مجاز نیست")
        return d

    def num(d, k):
        return float(np.asarray(d[k], dtype=float).ravel()[0])

    def new_id():
        i = S["next_id"]
        S["next_id"] += 1
        return i

    def pin_parse(name, v):
        t = text(name, v, "pin")
        m = re.fullmatch(r"([DA])(\d+)", t)
        if not m:
            err(name, f"پین ناشناخته: {t}")
        return t, m.group(1), int(m.group(2))

    def board_state(d):
        return S["boards"].setdefault(
            int(num(d, "Id")),
            {"modes": {}, "digital": {}, "i2c": []})

    def check_pin(name, d, pin, kind, idx):
        dhi, ahi = BOARDS[d["Board"]][:2]
        hi = dhi if kind == "D" else ahi
        if idx < (2 if kind == "D" else 0) or idx > hi:
            err(name, f"پین {pin} روی {d['Board']} نیست")

    def quantize(x, levels):
        """Round half away from zero to a levels grid."""
        return math.floor(x * levels + 0.5) / levels

    # ---------- board ----------
    def arduino_fn(it, a):
        port, board, rest = "SIM746", "Uno", list(a)
        if rest and text_of(rest[0]) is not None:
            port = text("arduino", rest.pop(0), "port")
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]) in BOARDS:
            board = text("arduino", rest.pop(0), "board")
        libs = ["I2C", "RotaryEncoder", "SPI", "Servo",
                "ShiftRegister", "Ultrasonic"]
        vref = BOARDS[board][4]
        for k, v in pairs("arduino", rest).items():
            if k == "Libraries":
                t = text_of(v)
                if t is not None:
                    libs = [t]
                elif isinstance(v, CellArray):
                    libs = [text("arduino", c, "Libraries")
                            for row in v.data for c in row]
                else:
                    err("arduino", "Libraries متن یا سلول باشد")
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
            elif k in ("AnalogReferenceMode", "BaudRate",
                       "TraceOn", "ForceBuildOn"):
                pass  # accepted, no hardware to apply to
            else:
                err("arduino", f"ویژگی ناشناخته: {k}")
        dhi, ahi, pwm, buses, _, bits = BOARDS[board]
        bid = new_id()
        S["boards"][bid] = {"modes": {}, "digital": {},
                            "i2c": []}
        pins = [f"D2-D{dhi}", f"A0-A{ahi}"]
        return struct(
            ["Type", "Id", "Port", "Board",
             "AvailablePins", "AvailableDigitalPins",
             "AvailablePWMPins", "AvailableAnalogPins",
             "AvailableI2CBusIDs", "Libraries",
             "AnalogReferenceVoltage", "AnalogVoltages",
             "I2CAddresses", "ADCBits"],
            {"Type": "arduino", "Id": sc(bid),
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
             "AnalogReferenceVoltage": sc(vref),
             "AnalogVoltages": np.zeros((1, ahi + 1)),
             "I2CAddresses": np.zeros((1, 0)),
             "ADCBits": sc(bits)})

    def configure_pin(it, a):
        if len(a) not in (2, 3):
            err("configurePin", "برد و پین و حالت لازم است")
        d = fields_of("configurePin", a[0], ("arduino",))
        pin, kind, idx = pin_parse("configurePin", a[1])
        check_pin("configurePin", d, pin, kind, idx)
        st = board_state(d)
        if len(a) == 3:
            mode = text("configurePin", a[2], "mode")
            if mode not in MODES:
                err("configurePin", f"حالت ناشناخته: {mode}")
            st["modes"][pin] = mode
            return mode
        return st["modes"].get(pin, "Unset")

    def write_digital(it, a):
        if len(a) != 3:
            err("writeDigitalPin", "برد و پین و مقدار لازم است")
        d = fields_of("writeDigitalPin", a[0], ("arduino",))
        pin, kind, idx = pin_parse("writeDigitalPin", a[1])
        check_pin("writeDigitalPin", d, pin, kind, idx)
        v = scalar("writeDigitalPin", a[2], "value")
        if v not in (0.0, 1.0):
            err("writeDigitalPin", "مقدار ۰ یا ۱ باشد")
        board_state(d)["digital"][pin] = v
        return sc(v)

    def read_digital(it, a):
        if len(a) != 2:
            err("readDigitalPin", "برد و پین لازم است")
        d = fields_of("readDigitalPin", a[0], ("arduino",))
        pin, kind, idx = pin_parse("readDigitalPin", a[1])
        check_pin("readDigitalPin", d, pin, kind, idx)
        st = board_state(d)
        if pin in st["digital"]:
            return sc(st["digital"][pin])
        return sc(1.0 if st["modes"].get(pin) == "Pullup"
                  else 0.0)

    def read_voltage(it, a):
        if len(a) != 2:
            err("readVoltage", "برد و پین آنالوگ لازم است")
        d = fields_of("readVoltage", a[0], ("arduino",))
        pin, kind, idx = pin_parse("readVoltage", a[1])
        if kind != "A":
            err("readVoltage", "پین آنالوگ لازم است")
        check_pin("readVoltage", d, pin, kind, idx)
        volts = np.asarray(d["AnalogVoltages"],
                           dtype=float).ravel()
        if idx >= volts.size:
            err("readVoltage", f"پین {pin} نیست")
        vref = num(d, "AnalogReferenceVoltage")
        v = float(volts[idx])
        if not np.isfinite(v) or v < 0 or v > vref:
            err("readVoltage",
                "ولتاژ شبیه‌سازی میان ۰ و مرجع باشد")
        levels = 2 ** int(num(d, "ADCBits"))
        code = min(levels - 1,
                   math.floor(v / vref * levels))
        return sc(code / levels * vref)

    def pwm_pin(name, d, v):
        pin, kind, idx = pin_parse(name, v)
        if kind != "D" or idx not in BOARDS[d["Board"]][2]:
            err(name, f"پین {pin} PWM نیست")
        return pin

    def write_pwm_duty(it, a):
        if len(a) != 3:
            err("writePWMDutyCycle",
                "برد و پین و چرخهٔ وظیفه لازم است")
        d = fields_of("writePWMDutyCycle", a[0],
                      ("arduino",))
        pwm_pin("writePWMDutyCycle", d, a[1])
        duty = scalar("writePWMDutyCycle", a[2], "duty")
        if duty < 0 or duty > 1:
            err("writePWMDutyCycle",
                "چرخهٔ وظیفه میان ۰ و ۱ باشد")
        return sc(quantize(duty, 255))

    def write_pwm_voltage(it, a):
        if len(a) != 3:
            err("writePWMVoltage",
                "برد و پین و ولتاژ لازم است")
        d = fields_of("writePWMVoltage", a[0], ("arduino",))
        pwm_pin("writePWMVoltage", d, a[1])
        vref = num(d, "AnalogReferenceVoltage")
        v = scalar("writePWMVoltage", a[2], "voltage")
        if v < 0 or v > vref:
            err("writePWMVoltage",
                "ولتاژ میان ۰ و مرجع باشد")
        return sc(quantize(v / vref, 255) * vref)

    def play_tone(it, a):
        if len(a) not in (3, 4):
            err("playTone", "برد و پین و بسامد لازم است")
        d = fields_of("playTone", a[0], ("arduino",))
        pin, kind, idx = pin_parse("playTone", a[1])
        check_pin("playTone", d, pin, kind, idx)
        freq = scalar("playTone", a[2], "frequency")
        if freq <= 0:
            err("playTone", "بسامد مثبت باشد")
        if len(a) == 4 and scalar(
                "playTone", a[3], "duration") < 0:
            err("playTone", "مدت نامنفی باشد")
        return sc(1.0 / freq)

    def scan_i2c(it, a):
        if len(a) not in (1, 2):
            err("scanI2CBus", "برد لازم است")
        d = fields_of("scanI2CBus", a[0], ("arduino",))
        if len(a) == 2:
            bus = scalar("scanI2CBus", a[1], "bus")
            if bus not in BOARDS[d["Board"]][3]:
                err("scanI2CBus", f"گذرگاه {bus:g} نیست")
        addrs = set(board_state(d)["i2c"])
        addrs.update(int(x) for x in np.asarray(
            d["I2CAddresses"], dtype=float).ravel())
        return CellArray(
            [[f"0x{x:02X}" for x in sorted(addrs)]])

    # ---------- peripherals ----------
    def servo_fn(it, a):
        if len(a) < 2:
            err("servo", "برد و پین لازم است")
        d = fields_of("servo", a[0], ("arduino",))
        pin, kind, idx = pin_parse("servo", a[1])
        check_pin("servo", d, pin, kind, idx)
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
        sid = new_id()
        S["servos"][sid] = 0.0
        return struct(
            ["Type", "Id", "Pin", "MinPulseDuration",
             "MaxPulseDuration", "Position",
             "PulseDuration"],
            {"Type": "servo", "Id": sc(sid), "Pin": pin,
             "MinPulseDuration": sc(lo),
             "MaxPulseDuration": sc(hi),
             "Position": sc(0.0),
             "PulseDuration": sc(lo)})

    def write_position(it, a):
        if len(a) != 2:
            err("writePosition", "سروو و موقعیت لازم است")
        d = fields_of("writePosition", a[0], ("servo",))
        pos = scalar("writePosition", a[1], "position")
        if pos < 0 or pos > 1:
            err("writePosition", "موقعیت میان ۰ و ۱ باشد")
        S["servos"][int(num(d, "Id"))] = pos
        lo, hi = num(d, "MinPulseDuration"), \
            num(d, "MaxPulseDuration")
        return sc(lo + pos * (hi - lo))

    def read_position(it, a):
        if len(a) != 1:
            err("readPosition", "سروو لازم است")
        d = fields_of("readPosition", a[0], ("servo",))
        return sc(S["servos"].get(int(num(d, "Id")), 0.0))

    def rotary_encoder(it, a):
        if len(a) not in (3, 4):
            err("rotaryEncoder",
                "برد و دو کانال و ppr لازم است")
        d = fields_of("rotaryEncoder", a[0], ("arduino",))
        cha, ka, ia = pin_parse("rotaryEncoder", a[1])
        chb, kb, ib = pin_parse("rotaryEncoder", a[2])
        check_pin("rotaryEncoder", d, cha, ka, ia)
        check_pin("rotaryEncoder", d, chb, kb, ib)
        if cha == chb:
            err("rotaryEncoder", "دو کانال جدا باشند")
        ppr = scalar("rotaryEncoder", a[3], "ppr") \
            if len(a) == 4 else 0.0
        if ppr < 0 or ppr != int(ppr):
            err("rotaryEncoder", "ppr صحیح نامنفی باشد")
        eid = new_id()
        S["encoders"][eid] = 0.0
        return struct(
            ["Type", "Id", "ChannelA", "ChannelB",
             "PulsesPerRevolution", "Count",
             "ElapsedTime"],
            {"Type": "rotaryEncoder", "Id": sc(eid),
             "ChannelA": cha, "ChannelB": chb,
             "PulsesPerRevolution": sc(ppr),
             "Count": sc(0.0), "ElapsedTime": sc(1.0)})

    def reset_count(it, a):
        if len(a) not in (1, 2):
            err("resetCount", "انکودر لازم است")
        d = fields_of("resetCount", a[0],
                      ("rotaryEncoder",))
        v = scalar("resetCount", a[1], "count") \
            if len(a) == 2 else 0.0
        S["encoders"][int(num(d, "Id"))] = v
        return sc(v)

    def read_count(it, a):
        if len(a) != 1:
            err("readCount", "انکودر لازم است")
        d = fields_of("readCount", a[0],
                      ("rotaryEncoder",))
        count = S["encoders"].get(int(num(d, "Id")), 0.0)
        return multi_out(it, [sc(count),
                              sc(num(d, "ElapsedTime"))])

    def read_speed(it, a):
        if len(a) != 1:
            err("readSpeed", "انکودر لازم است")
        d = fields_of("readSpeed", a[0],
                      ("rotaryEncoder",))
        ppr = num(d, "PulsesPerRevolution")
        if ppr <= 0:
            err("readSpeed", "ppr لازم است")
        elapsed = num(d, "ElapsedTime")
        if elapsed <= 0:
            err("readSpeed", "ElapsedTime مثبت باشد")
        base = S["encoders"].get(int(num(d, "Id")), 0.0)
        delta = num(d, "Count") - base
        # X4 decoding: 4 counts per pulse cycle
        return sc(delta / (4 * ppr) * 2 * math.pi
                  / elapsed)

    def ultrasonic_fn(it, a):
        if len(a) != 3:
            err("ultrasonic",
                "برد و پین ماشه و پژواک لازم است")
        d = fields_of("ultrasonic", a[0], ("arduino",))
        trig, kt, it_ = pin_parse("ultrasonic", a[1])
        echo, ke, ie = pin_parse("ultrasonic", a[2])
        check_pin("ultrasonic", d, trig, kt, it_)
        check_pin("ultrasonic", d, echo, ke, ie)
        return struct(
            ["Type", "TriggerPin", "EchoPin", "EchoTime",
             "SpeedOfSound"],
            {"Type": "ultrasonic", "TriggerPin": trig,
             "EchoPin": echo, "EchoTime": sc(0.0),
             "SpeedOfSound": sc(343.0)})

    def read_distance(it, a):
        if len(a) != 1:
            err("readDistance", "حسگر اولتراسونیک لازم است")
        d = fields_of("readDistance", a[0],
                      ("ultrasonic",))
        t = num(d, "EchoTime")
        if t < 0:
            err("readDistance", "EchoTime نامنفی باشد")
        if t == 0:
            return sc(math.inf)
        return sc(num(d, "SpeedOfSound") * t / 2)

    def shift_register(it, a):
        if len(a) < 4:
            err("shiftRegister",
                "برد و مدل و پین‌ها لازم است")
        d = fields_of("shiftRegister", a[0], ("arduino",))
        model = text("shiftRegister", a[1],
                     "model").upper()
        if model not in ("74HC165", "74HC595", "74HC164"):
            err("shiftRegister", f"مدل ناشناخته: {model}")
        rest = list(a[2:])
        value = 0
        if len(rest) >= 2 and text_of(rest[-2]) == "Value":
            value = int(scalar("shiftRegister", rest[-1],
                               "Value"))
            rest = rest[:-2]
            if value < 0 or value > 255:
                err("shiftRegister",
                    "Value میان ۰ و ۲۵۵ باشد")
        pins = []
        for v in rest:
            pin, kind, idx = pin_parse("shiftRegister", v)
            check_pin("shiftRegister", d, pin, kind, idx)
            pins.append(pin)
        if not 2 <= len(pins) <= 4:
            err("shiftRegister", "دو تا چهار پین لازم است")
        bits = [(value >> (7 - i)) & 1 for i in range(8)]
        return struct(
            ["Type", "Model", "Pins", "Value", "Bits",
             "NumBits"],
            {"Type": "shiftRegister", "Model": model,
             "Pins": CellArray([pins]),
             "Value": sc(value),
             "Bits": np.array([bits], dtype=float),
             "NumBits": sc(8)})

    def addon_fn(it, a):
        if len(a) != 2:
            err("addon", "برد و نام کتابخانه لازم است")
        d = fields_of("addon", a[0], ("arduino",))
        lib = text("addon", a[1], "library")
        if lib not in LIBRARIES:
            err("addon", f"کتابخانهٔ ناشناخته: {lib}")
        addr = 0x60 if lib == "Adafruit/MotorShieldV2" \
            else 0
        if addr:
            st = board_state(d)
            if addr not in st["i2c"]:
                st["i2c"].append(addr)
        return struct(
            ["Type", "Library", "I2CAddress"],
            {"Type": "addon", "Library": lib,
             "I2CAddress": sc(addr)})

    def shield_of(name, v):
        d = fields_of(name, v, ("addon", "motorCarrier"))
        return d

    def dcmotor_fn(it, a):
        if len(a) < 2:
            err("dcmotor", "شیلد و شمارهٔ موتور لازم است")
        shield_of("dcmotor", a[0])
        motor = scalar("dcmotor", a[1], "motornum")
        if motor != int(motor) or not 1 <= motor <= 4:
            err("dcmotor", "شمارهٔ موتور میان ۱ و ۴ باشد")
        speed = 0.0
        for k, v in pairs("dcmotor", a[2:]).items():
            if k == "Speed":
                speed = scalar("dcmotor", v, k)
            else:
                err("dcmotor", f"ویژگی ناشناخته: {k}")
        if speed < -1 or speed > 1:
            err("dcmotor", "Speed میان ‎-۱ و ۱ باشد")
        return struct(
            ["Type", "MotorNumber", "Speed", "PWMValue",
             "Direction"],
            {"Type": "dcmotor", "MotorNumber": sc(motor),
             "Speed": sc(speed),
             "PWMValue": sc(math.floor(
                 abs(speed) * 255 + 0.5)),
             "Direction": sc((speed > 0) - (speed < 0))})

    def stepper_fn(it, a):
        if len(a) < 3:
            err("stepper",
                "شیلد و شماره و گام بر دور لازم است")
        shield_of("stepper", a[0])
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
                step_type = text("stepper", v, k)
                if step_type not in ("Single", "Double",
                                     "Interleave",
                                     "Microstep"):
                    err("stepper",
                        f"StepType ناشناخته: {step_type}")
            else:
                err("stepper", f"ویژگی ناشناخته: {k}")
        if rpm < 0 or rpm > 32767:
            err("stepper", "RPM میان ۰ و ۳۲۷۶۷ باشد")
        return struct(
            ["Type", "MotorNumber",
             "StepsPerRevolution", "RPM", "StepType",
             "StepAngle", "StepPeriod"],
            {"Type": "stepper", "MotorNumber": sc(motor),
             "StepsPerRevolution": sc(sprev),
             "RPM": sc(rpm), "StepType": step_type,
             "StepAngle": sc(360.0 / sprev),
             "StepPeriod": sc(60.0 / (rpm * sprev)
                              if rpm > 0 else math.inf)})

    def motor_carrier(it, a):
        if len(a) != 1:
            err("motorCarrier", "برد لازم است")
        fields_of("motorCarrier", a[0], ("arduino",))
        return struct(
            ["Type", "NumDCMotors", "NumServos",
             "NumEncoders"],
            {"Type": "motorCarrier", "NumDCMotors": sc(4),
             "NumServos": sc(2), "NumEncoders": sc(2)})

    def pid_motor(it, a):
        if len(a) < 2:
            err("pidMotor", "کریر و کانال لازم است")
        fields_of("pidMotor", a[0], ("motorCarrier",))
        channel = scalar("pidMotor", a[1], "channel")
        if channel != int(channel) \
                or not 1 <= channel <= 4:
            err("pidMotor", "کانال میان ۱ و ۴ باشد")
        gains = {"Kp": 0.0, "Ki": 0.0, "Kd": 0.0}
        for k, v in pairs("pidMotor", a[2:]).items():
            if k in gains:
                gains[k] = scalar("pidMotor", v, k)
            else:
                err("pidMotor", f"ویژگی ناشناخته: {k}")
        return struct(
            ["Type", "Channel", "Kp", "Ki", "Kd"],
            {"Type": "pidMotor", "Channel": sc(channel),
             "Kp": sc(gains["Kp"]), "Ki": sc(gains["Ki"]),
             "Kd": sc(gains["Kd"])})

    def list_libraries(it, a):
        if a:
            err("listArduinoLibraries", "ورودی لازم نیست")
        return CellArray([[lib] for lib in LIBRARIES])

    def arduino_setup(it, a):
        if a:
            err("arduinosetup", "ورودی لازم نیست")
        return sc(1.0)

    DESC = {}
    EX = {}

    def reg(name, fn, desc, ex, arity=(-1, 1)):
        DESC[name] = desc
        EX[name] = ex
        return fn, arity

    FNS = {}
    FNS["arduino"] = reg(
        "arduino", arduino_fn,
        "اتصال شبیه‌سازی‌شده به برد آردوینو (Uno پیش‌فرض).",
        "a=arduino('COM4','Uno');"
        " s=a.AnalogReferenceVoltage;", (-1, 1))
    FNS["configurePin"] = reg(
        "configurePin", configure_pin,
        "تنظیم یا خواندن حالت پین؛ حالت تنظیم‌شده برمی‌گردد.",
        "a=arduino(); s=strcmp(configurePin(a,'D2',"
        "'DigitalInput'),'DigitalInput');", (-1, 1))
    FNS["readDigitalPin"] = reg(
        "readDigitalPin", read_digital,
        "خواندن مقدار دیجیتال پین شبیه‌سازی‌شده.",
        "a=arduino(); writeDigitalPin(a,'D13',1);"
        " s=readDigitalPin(a,'D13');", (2, 1))
    FNS["writeDigitalPin"] = reg(
        "writeDigitalPin", write_digital,
        "نوشتن ۰ یا ۱ روی پین دیجیتال.",
        "a=arduino(); s=writeDigitalPin(a,'D13',1);",
        (3, 1))
    FNS["readVoltage"] = reg(
        "readVoltage", read_voltage,
        "ولتاژ آنالوگ کوانتیدهٔ ADC از AnalogVoltages.",
        "a=arduino(); a.AnalogVoltages(1)=2.5;"
        " s=readVoltage(a,'A0');", (2, 1))
    FNS["writePWMDutyCycle"] = reg(
        "writePWMDutyCycle", write_pwm_duty,
        "چرخهٔ وظیفهٔ PWM هشت‌بیتی کوانتیده برمی‌گردد.",
        "a=arduino(); s=writePWMDutyCycle(a,'D9',0.5);",
        (3, 1))
    FNS["writePWMVoltage"] = reg(
        "writePWMVoltage", write_pwm_voltage,
        "ولتاژ متوسط PWM هشت‌بیتی کوانتیده برمی‌گردد.",
        "a=arduino(); s=writePWMVoltage(a,'D9',2.5);",
        (3, 1))
    FNS["playTone"] = reg(
        "playTone", play_tone,
        "نواخت روی پین؛ دورهٔ موج 1/f برمی‌گردد.",
        "a=arduino(); s=playTone(a,'D8',440,0.5);",
        (-1, 1))
    FNS["scanI2CBus"] = reg(
        "scanI2CBus", scan_i2c,
        "نشانی‌های I2C شبیه‌سازی‌شده به صورت سلول هگز.",
        "a=arduino(); sh=addon(a,"
        "'Adafruit/MotorShieldV2');"
        " c=scanI2CBus(a); s=strcmp(c{1},'0x60');",
        (-1, 1))
    FNS["servo"] = reg(
        "servo", servo_fn,
        "سروو با MinPulseDuration و MaxPulseDuration.",
        "a=arduino(); sv=servo(a,'D9');"
        " s=sv.MinPulseDuration;", (-1, 1))
    FNS["writePosition"] = reg(
        "writePosition", write_position,
        "موقعیت سروو میان ۰ و ۱؛ پهنای پالس برمی‌گردد.",
        "a=arduino(); sv=servo(a,'D9');"
        " s=writePosition(sv,0.5);", (2, 1))
    FNS["readPosition"] = reg(
        "readPosition", read_position,
        "آخرین موقعیت نوشته‌شدهٔ سروو.",
        "a=arduino(); sv=servo(a,'D9');"
        " writePosition(sv,0.25); s=readPosition(sv);",
        (1, 1))
    FNS["rotaryEncoder"] = reg(
        "rotaryEncoder", rotary_encoder,
        "انکودر چرخشی با دو کانال و ppr اختیاری.",
        "a=arduino(); e=rotaryEncoder(a,'D2','D3',180);"
        " s=e.PulsesPerRevolution;", (-1, 1))
    FNS["readCount"] = reg(
        "readCount", read_count,
        "[count,time] شمارش انکودر با رمزگشایی X4.",
        "a=arduino(); e=rotaryEncoder(a,'D2','D3',180);"
        " resetCount(e,7); [c,t]=readCount(e); s=c;",
        (1, 2))
    FNS["readSpeed"] = reg(
        "readSpeed", read_speed,
        "سرعت زاویه‌ای rad/s از شمارش X4 و ElapsedTime.",
        "a=arduino(); e=rotaryEncoder(a,'D2','D3',180);"
        " resetCount(e,0); e.Count=720;"
        " e.ElapsedTime=2; s=readSpeed(e);", (1, 1))
    FNS["resetCount"] = reg(
        "resetCount", reset_count,
        "نشاندن شمارش انکودر روی صفر یا مقدار داده‌شده.",
        "a=arduino(); e=rotaryEncoder(a,'D2','D3',180);"
        " s=resetCount(e,5);", (-1, 1))
    FNS["ultrasonic"] = reg(
        "ultrasonic", ultrasonic_fn,
        "حسگر اولتراسونیک با پین ماشه و پژواک.",
        "a=arduino(); u=ultrasonic(a,'D12','D13');"
        " s=u.SpeedOfSound;", (3, 1))
    FNS["readDistance"] = reg(
        "readDistance", read_distance,
        "فاصلهٔ متر از EchoTime: ‏343*t/2.",
        "a=arduino(); u=ultrasonic(a,'D12','D13');"
        " u.EchoTime=0.002; s=readDistance(u);", (1, 1))
    FNS["shiftRegister"] = reg(
        "shiftRegister", shift_register,
        "رجیستر شیفت 74HC165/595/164 با بیت‌های MSB-first.",
        "a=arduino(); r=shiftRegister(a,'74HC595','D2',"
        "'D3','D4','Value',165); s=r.Value;", (-1, 1))
    FNS["addon"] = reg(
        "addon", addon_fn,
        "افزونهٔ شیلد؛ MotorShieldV2 نشانی I2C ‏0x60 دارد.",
        "a=arduino(); sh=addon(a,"
        "'Adafruit/MotorShieldV2'); s=sh.I2CAddress;",
        (2, 1))
    FNS["dcmotor"] = reg(
        "dcmotor", dcmotor_fn,
        "موتور DC شیلد با Speed میان ‎-۱ و ۱ و PWMValue.",
        "a=arduino(); sh=addon(a,"
        "'Adafruit/MotorShieldV2'); m=dcmotor(sh,1,"
        "'Speed',0.5); s=m.PWMValue;", (-1, 1))
    FNS["stepper"] = reg(
        "stepper", stepper_fn,
        "استپر شیلد با StepAngle و StepPeriod تحلیلی.",
        "a=arduino(); sh=addon(a,"
        "'Adafruit/MotorShieldV2'); sm=stepper(sh,1,200);"
        " s=sm.StepAngle;", (-1, 1))
    FNS["motorCarrier"] = reg(
        "motorCarrier", motor_carrier,
        "کریر موتور MKR/Nano شبیه‌سازی‌شده.",
        "a=arduino(); mc=motorCarrier(a);"
        " s=mc.NumDCMotors;", (1, 1))
    FNS["pidMotor"] = reg(
        "pidMotor", pid_motor,
        "موتور PID کریر با بهره‌های Kp و Ki و Kd.",
        "a=arduino(); mc=motorCarrier(a);"
        " p=pidMotor(mc,1,'Kp',2); s=p.Kp;", (-1, 1))
    FNS["listArduinoLibraries"] = reg(
        "listArduinoLibraries", list_libraries,
        "فهرست نه کتابخانهٔ مثال مستند آردوینو.",
        "lib=listArduinoLibraries(); s=numel(lib);",
        (0, 1))
    FNS["arduinosetup"] = reg(
        "arduinosetup", arduino_setup,
        "راه‌اندازی آردوینو؛ در تراز شبیه‌سازی و ۱ برمی‌گردد.",
        "s=arduinosetup();", (0, 1))

    out = {}
    for nm, (fn, arity) in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, arity, cat)
    return out
