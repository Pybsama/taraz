"""گام ۶۸۶ — هستهٔ Instrument Control Toolbox (لاین ۲).

نامزدها در PHASES-fa.md سنجیده شدند: Simulink Real-Time و
Powertrain و Vehicle Dynamics و Instrument Control و Data
Acquisition و Image Acquisition و DSP System و RF PCB و
Mixed-Signal و SerDes و Signal Integrity و Motor Control و
Battery و Hydro و Aerospace Blockset همگی صفر بار آمده‌اند و
Simscape و Automated Driving و ROS و OPC و Audio و
Communications و Antenna و Mapping و Lidar و Radar در PHASES
هستند؛ Instrument Control برداشته شد. در آغاز لاین شمار
builtinها ۵۳۸۷ بود و غیبت هر ۳۴ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۳۴ است
(لاین‌های موازی جمع کل را جابه‌جا می‌کنند). قراردادها از
صفحات رسمی MathWorks خوانده شد: visadev(resourceName) اتصال
VISA می‌سازد و visadevlist منابع را فهرست می‌کند
(https://uk.mathworks.com/help/instrument/visadev.html)؛
readline تا نخستین terminator می‌خواند و آن را برمی‌دارد و
writeline terminator را خودکار می‌افزاید و پیش‌فرض LF است و
configureTerminator(v,"CR/LF") صورت مستند است
(https://uk.mathworks.com/help/instrument/visadev.readline.html)؛
serialport(port,baudrate,Name,Value) با DataBits پیش‌فرض ۸ و
Terminator پیش‌فرض "LF" (یا "CR" و "CR/LF" و ۰ تا ۲۵۵) و
BytesAvailableFcnMode از configureCallback و getpinstatus و
setDTR و setRTS و serialbreak
(https://in.mathworks.com/help/instrument/serialport.html)؛
spi(vendor,boardIndex,port) با vendor از aardvark یا ni845x و
writeAndRead تمام‌دوطرفه است
(https://Se.mathworks.com/help/instrument/spi.html)؛
i2c(vendor,boardIndex,remoteAddress) با نشانی ۰ تا ۱۲۷ یا
صورت hex چون '50h' (https://www.mathworks.com/help/instrument/i2c.html)؛
قالب binblock همان IEEE 488.2 definite-length یعنی
#N<D><bytes> است
(https://in.mathworks.com/matlabcentral/answers/1598789-what-is-the-data-format-used-by-readbinblock-and-writebinblock-functions-in-instrument-control-toolb).
هستهٔ واقعی این فایل: تجزیهٔ رشتهٔ منبع VISA، رجیستری حالت
با بافر ورودی/خروجی، قاب‌بندی terminator خواندن/نوشتن جدا،
کدگذاری/گشودن binblock با precision و ByteOrder، نوشتن
باینری با precision، پاسخ SCPI برای *IDN? و echo حلقهٔ
بازگشتی برای بقیه، پین‌های سریال با منطق loopback
(CTS پیرو RTS و DSR/DCD پیرو DTR)، اعتبارسنجی پورت و baud و
DataBits و StopBits و Parity و نشانی I2C. شیء ساختار با
InstrClass و InstrId است و حالت در رجیستری می‌ماند (D1)؛
سخت‌افزار واقعی نیست و اتصال شبکه/سریال واقعی برقرار
نمی‌شود (D3). انحراف‌ها D1 تا D8 در fuzz686-fa.md. ثبت با
glob خودکار ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی
override نمی‌شود (read نام موجود با معنای دیگر است، D2).
"""
import re
import struct as _struct


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    cat = "Instrument Control Toolbox"

    REG = {}             # InstrId -> state dict
    NEXT = [686000]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def row(vals):
        return np.array([list(vals)], dtype=float) \
            if vals else np.zeros((1, 0))

    # ---------- argument helpers ----------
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

    def vec(name, v):
        t = text_of(v)
        if t is not None:
            return [float(b) for b in t.encode("latin-1")]
        a = np.asarray(as_array(v), dtype=float)
        return [float(x) for x in a.ravel()]

    def pairs(name, args):
        if len(args) % 2:
            err(name, "جفت نام-مقدار لازم است")
        out = []
        for i in range(0, len(args), 2):
            out.append((text(name, args[i]), args[i + 1]))
        return out

    # ---------- object state ----------
    def new_state(cls, props):
        NEXT[0] += 1
        st = {"cls": cls, "id": NEXT[0], "props": dict(props),
              "inbuf": bytearray(), "written": 0,
              "read_term": b"\n", "write_term": b"\n",
              "term_label": "LF", "byteorder": "little-endian",
              "timeout": 10.0, "cb_mode": "off", "cb_count": 64,
              "cb_fcn": "", "dtr": 0, "rts": 0, "breaks": 0,
              "triggers": 0, "status": "open", "tag": ""}
        REG[st["id"]] = st
        return st

    def obj(st):
        f = {"InstrClass": st["cls"], "InstrId": one(st["id"]),
             "Status": st["status"],
             "Terminator": st["term_label"],
             "ByteOrder": st["byteorder"],
             "Timeout": one(st["timeout"]),
             "NumBytesAvailable": one(len(st["inbuf"])),
             "NumBytesWritten": one(st["written"]),
             "BytesAvailableFcnMode": st["cb_mode"],
             "BytesAvailableFcnCount": one(st["cb_count"]),
             "Tag": st["tag"]}
        for k, v in st["props"].items():
            f[k] = one(v) if isinstance(v, (int, float)) else v
        return StructArray(list(f), [[f]])

    def state_of(name, v):
        if not isinstance(v, StructArray):
            err(name, "شیء ابزار لازم است")
        d = v.data[0][0]
        if "InstrId" not in d:
            err(name, "شیء ابزار لازم است")
        iid = int(np.asarray(d["InstrId"], dtype=float)
                  .ravel()[0])
        if iid not in REG:
            err(name, "شیء ابزار ناشناخته است")
        return REG[iid]

    def apply_common(name, st, args):
        for k, v in pairs(name, args):
            lk = k.lower()
            if lk == "byteorder":
                bo = text(name, v).strip().lower()
                if bo not in ("little-endian", "big-endian"):
                    err(name, "ByteOrder نادرست است")
                st["byteorder"] = bo
            elif lk == "timeout":
                t = num(name, v)
                if t < 0:
                    err(name, "Timeout منفی نمی‌شود")
                st["timeout"] = t
            elif lk == "tag":
                st["tag"] = text(name, v)
            elif lk == "terminator":
                set_term(name, st, v)
            else:
                err(name, f"گزینهٔ ناشناخته {k}")
        return st

    # ---------- terminators ----------
    TERM_BYTES = {"LF": b"\n", "CR": b"\r", "CR/LF": b"\r\n"}

    def term_bytes(name, v):
        t = text_of(v)
        if t is not None:
            key = t.strip().upper()
            if key in TERM_BYTES:
                return TERM_BYTES[key], key
            if len(t) == 1:
                return t.encode("latin-1"), t
            err(name, f"terminator ناشناخته {t}")
        n = num(name, v)
        if n != int(n) or not 0 <= n <= 255:
            err(name, "terminator عددی ۰ تا ۲۵۵ است")
        return bytes([int(n)]), str(int(n))

    def set_term(name, st, v, which="both"):
        b, label = term_bytes(name, v)
        if which in ("both", "read"):
            st["read_term"] = b
        if which in ("both", "write"):
            st["write_term"] = b
        if st["read_term"] == st["write_term"]:
            st["term_label"] = label if which == "both" \
                else st["term_label"]
        else:
            st["term_label"] = "custom"
        if which == "both":
            st["term_label"] = label

    # ---------- binary precision ----------
    FMT = {"uint8": ("B", 0, 255), "int8": ("b", -128, 127),
           "uint16": ("H", 0, 65535),
           "int16": ("h", -32768, 32767),
           "uint32": ("I", 0, 4294967295),
           "int32": ("i", -2147483648, 2147483647),
           "uint64": ("Q", 0, 18446744073709551615),
           "int64": ("q", -9223372036854775808,
                     9223372036854775807),
           "single": ("f", None, None),
           "double": ("d", None, None)}

    def encode(name, st, vals, prec):
        if prec not in FMT:
            err(name, f"precision ناشناخته {prec}")
        code, lo, hi = FMT[prec]
        endian = "<" if st["byteorder"] == "little-endian" \
            else ">"
        out = bytearray()
        for x in vals:
            if lo is not None:
                if x != int(x) or not lo <= x <= hi:
                    err(name, f"مقدار بیرون بازهٔ {prec}")
                x = int(x)
            out += _struct.pack(endian + code, x)
        return bytes(out)

    def decode(name, st, data, prec):
        if prec not in FMT:
            err(name, f"precision ناشناخته {prec}")
        code = FMT[prec][0]
        size = _struct.calcsize(code)
        if len(data) % size:
            err(name, "طول داده با precision نمی‌خواند")
        endian = "<" if st["byteorder"] == "little-endian" \
            else ">"
        return [float(_struct.unpack_from(endian + code,
                                           data, i)[0])
                for i in range(0, len(data), size)]

    def feed(st, data):
        """Loopback echo: written bytes become readable."""
        st["inbuf"] += data
        st["written"] += len(data)
        return len(data)

    # ---------- constructors ----------
    def b_visadev(it, a):
        name = "visadev"
        if not 1 <= len(a) <= 3:
            err(name, "visadev(resourceName) است")
        res = text(name, a[0]).strip()
        if not res:
            err(name, "نام منبع تهی نمی‌شود")
        props = {"ResourceName": res, "Interface": "VISA",
                 "BoardIndex": 0.0, "PrimaryAddress": 0.0}
        m = re.match(r"(?i)^(GPIB|USB|TCPIP|ASRL|VXI|PXI)"
                     r"(\d*)::(.+)$", res)
        alias = re.match(r"(?i)^COM(\d+)$", res)
        if m:
            props["Interface"] = m.group(1).upper()
            props["BoardIndex"] = float(m.group(2) or 0)
            rest = m.group(3)
            first = rest.split("::")[0]
            if first.isdigit():
                props["PrimaryAddress"] = float(first)
            if props["Interface"] == "TCPIP":
                parts = rest.split("::")
                props["Address"] = parts[0]
                if len(parts) > 1 and parts[1].isdigit():
                    props["Port"] = float(parts[1])
        elif alias:
            props["Interface"] = "ASRL"
            props["PrimaryAddress"] = float(alias.group(1))
        else:
            err(name, f"نام منبع VISA ناشناخته {res} (D6)")
        st = new_state("visadev", props)
        if len(a) > 1:
            apply_common(name, st, a[1:])
        return obj(st)

    def port_num(name, v):
        p = num(name, v)
        if p != int(p) or not 0 <= p <= 65535:
            err(name, "پورت ۰ تا ۶۵۵۳۵ است")
        return float(p)

    def b_tcpclient(it, a):
        name = "tcpclient"
        if len(a) < 2:
            err(name, "tcpclient(address,port) است")
        st = new_state("tcpclient",
                       {"Address": text(name, a[0]),
                        "Port": port_num(name, a[1])})
        if len(a) > 2:
            apply_common(name, st, a[2:])
        return obj(st)

    def b_tcpserver(it, a):
        name = "tcpserver"
        if len(a) == 1:
            addr, port = "0.0.0.0", port_num(name, a[0])
            rest = []
        elif len(a) >= 2:
            addr = text(name, a[0])
            port = port_num(name, a[1])
            rest = a[2:]
        else:
            err(name, "tcpserver(address,port) است")
        st = new_state("tcpserver",
                       {"Address": addr, "Port": port,
                        "Connected": 0.0})
        if rest:
            apply_common(name, st, rest)
        return obj(st)

    def b_udpport(it, a):
        name = "udpport"
        props = {"LocalHost": "0.0.0.0", "LocalPort": 0.0,
                 "DatagramTerminateMode": "off"}
        rest = list(a)
        if rest and text_of(rest[0]) is not None and \
                text_of(rest[0]).strip().lower() in \
                ("datagram", "byte"):
            mode = text_of(rest[0]).strip().lower()
            props["DatagramTerminateMode"] = \
                "on" if mode == "datagram" else "off"
            rest = rest[1:]
        st = new_state("udpport", props)
        extra = []
        for k, v in pairs(name, rest):
            lk = k.lower()
            if lk == "localhost":
                st["props"]["LocalHost"] = text(name, v)
            elif lk == "localport":
                st["props"]["LocalPort"] = port_num(name, v)
            elif lk in ("byteorder", "timeout", "tag",
                        "terminator"):
                extra += [k, v]
            else:
                err(name, f"گزینهٔ ناشناخته {k}")
        if extra:
            apply_common(name, st, extra)
        return obj(st)

    def b_serialport(it, a):
        name = "serialport"
        if len(a) < 2:
            err(name, "serialport(port,baudrate) است")
        baud = num(name, a[1])
        if baud <= 0:
            err(name, "baudrate مثبت است")
        props = {"Port": text(name, a[0]), "BaudRate": baud,
                 "DataBits": 8.0, "StopBits": 1.0,
                 "Parity": "none", "FlowControl": "none"}
        st = new_state("serialport", props)
        extra = []
        for k, v in pairs(name, a[2:]):
            lk = k.lower()
            if lk == "databits":
                d = num(name, v)
                if d not in (5, 6, 7, 8):
                    err(name, "DataBits از ۵ تا ۸ است")
                st["props"]["DataBits"] = d
            elif lk == "stopbits":
                s = num(name, v)
                if s not in (1, 1.5, 2):
                    err(name, "StopBits برابر ۱ یا ۱٫۵ یا ۲")
                st["props"]["StopBits"] = s
            elif lk == "parity":
                p = text(name, v).strip().lower()
                if p not in ("none", "odd", "even", "mark",
                             "space"):
                    err(name, "Parity ناشناخته است")
                st["props"]["Parity"] = p
            elif lk == "flowcontrol":
                fc = text(name, v).strip().lower()
                if fc not in ("none", "hardware", "software"):
                    err(name, "FlowControl ناشناخته است")
                st["props"]["FlowControl"] = fc
            elif lk in ("byteorder", "timeout", "tag",
                        "terminator"):
                extra += [k, v]
            else:
                err(name, f"گزینهٔ ناشناخته {k}")
        if extra:
            apply_common(name, st, extra)
        return obj(st)

    def vendor(name, v, allowed):
        t = text(name, v).strip()
        for cand in allowed:
            if t.lower() == cand.lower():
                return cand
        err(name, f"vendor باید {' یا '.join(allowed)} باشد")

    def b_spi(it, a):
        name = "spi"
        if len(a) != 3:
            err(name, "spi(vendor,boardIndex,port) است")
        vend = vendor(name, a[0], ("aardvark", "ni845x"))
        board = num(name, a[1])
        port = num(name, a[2])
        if board < 0 or board != int(board):
            err(name, "boardIndex نامنفی است")
        if port != 0:
            err(name, "port در spi برابر ۰ است")
        return obj(new_state("spi",
                             {"Vendor": vend,
                              "BoardIndex": board,
                              "Port": port}))

    def i2c_addr(name, v):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            try:
                addr = int(s[:-1], 16) if s.endswith("h") \
                    else int(s, 0)
            except ValueError:
                err(name, f"نشانی I2C ناشناخته {t}")
        else:
            addr = num(name, v)
            if addr != int(addr):
                err(name, "نشانی I2C صحیح است")
            addr = int(addr)
        if not 0 <= addr <= 127:
            err(name, "نشانی I2C از ۰ تا ۱۲۷ است")
        return float(addr)

    def b_i2c(it, a):
        name = "i2c"
        if len(a) != 3:
            err(name, "i2c(vendor,boardIndex,remoteAddress) "
                      "است")
        vend = vendor(name, a[0], ("Aardvark", "NI845x"))
        board = num(name, a[1])
        if board < 0 or board != int(board):
            err(name, "boardIndex نامنفی است")
        return obj(new_state("i2c",
                             {"Vendor": vend,
                              "BoardIndex": board,
                              "RemoteAddress":
                              i2c_addr(name, a[2])}))

    def adapter(cls):
        def fn(it, a):
            if len(a) > 1:
                err(cls, f"{cls}([serialNumber]) است")
            serial = ""
            if a:
                t = text_of(a[0])
                serial = t if t is not None else \
                    str(int(num(cls, a[0])))
            return obj(new_state(cls,
                                 {"SerialNumber": serial}))
        return fn

    def b_device(it, a):
        name = "device"
        if len(a) != 2:
            err(name, "device(adapter,address) است")
        ad = state_of(name, a[0])
        if ad["cls"] not in ("aardvark", "ni845x"):
            err(name, "adapter باید aardvark یا ni845x باشد")
        return obj(new_state("device",
                             {"Adapter": ad["cls"],
                              "RemoteAddress":
                              i2c_addr(name, a[1])}))

    # ---------- discovery ----------
    def find_cls(cls):
        objs = [obj(st) for st in REG.values()
                if cls is None or st["cls"] == cls]
        return CellArray([objs]) if objs else CellArray([[]])

    def b_visadevlist(it, a):
        names = [st["props"].get("ResourceName", "")
                 for st in REG.values()
                 if st["cls"] == "visadev"]
        return CellArray([names]) if names else CellArray([[]])

    def b_serialportlist(it, a):
        names = [st["props"].get("Port", "")
                 for st in REG.values()
                 if st["cls"] == "serialport"]
        return CellArray([names]) if names else CellArray([[]])

    def b_instrhwinfo(it, a):
        name = "instrhwinfo"
        iface = text(name, a[0]).strip().lower() if a else ""
        counts = {}
        for st in REG.values():
            counts[st["cls"]] = counts.get(st["cls"], 0) + 1
        f = {"InstalledAdaptors":
             CellArray([sorted(counts)]) if counts
             else CellArray([[]]),
             "NumObjects": one(sum(counts.values())),
             "Interface": iface or "all"}
        for cls in ("visadev", "tcpclient", "tcpserver",
                    "udpport", "serialport", "spi", "i2c"):
            f["Num_" + cls] = one(counts.get(cls, 0))
        return StructArray(list(f), [[f]])

    # ---------- read/write ----------
    IDN = "Taraz,LoopbackInstrument,686,1.0"

    def b_writeline(it, a):
        name = "writeline"
        if len(a) != 2:
            err(name, "writeline(obj,text) است")
        st = state_of(name, a[0])
        line = text(name, a[1])
        reply = IDN if line.strip() == "*IDN?" else line
        data = reply.encode("latin-1") + st["read_term"]
        st["written"] += len(line.encode("latin-1")) + \
            len(st["write_term"])
        st["inbuf"] += data
        return one(len(line.encode("latin-1")) +
                   len(st["write_term"]))

    def do_readline(name, st):
        idx = st["inbuf"].find(st["read_term"])
        if idx < 0:
            err(name, "terminator در بافر نیست؛ timeout (D5)")
        line = bytes(st["inbuf"][:idx]).decode("latin-1")
        del st["inbuf"][:idx + len(st["read_term"])]
        return line

    def b_readline(it, a):
        if len(a) != 1:
            err("readline", "readline(obj) است")
        return do_readline("readline", state_of("readline",
                                                a[0]))

    def b_writeread(it, a):
        if len(a) != 2:
            err("writeread", "writeread(obj,text) است")
        st = state_of("writeread", a[0])
        b_writeline(it, a)
        return do_readline("writeread", st)

    def prec_of(name, a, idx, default="uint8"):
        if len(a) > idx:
            return text(name, a[idx]).strip().lower()
        return default

    def b_write(it, a):
        name = "write"
        if not 2 <= len(a) <= 3:
            err(name, "write(obj,data[,precision]) است")
        st = state_of(name, a[0])
        data = encode(name, st, vec(name, a[1]),
                      prec_of(name, a, 2))
        return one(feed(st, data))

    def b_writebinblock(it, a):
        name = "writebinblock"
        if not 2 <= len(a) <= 3:
            err(name, "writebinblock(obj,data[,precision]) است")
        st = state_of(name, a[0])
        payload = encode(name, st, vec(name, a[1]),
                         prec_of(name, a, 2))
        size = str(len(payload))
        header = ("#" + str(len(size)) + size).encode()
        return one(feed(st, header + payload))

    def b_readbinblock(it, a):
        name = "readbinblock"
        if not 1 <= len(a) <= 2:
            err(name, "readbinblock(obj[,precision]) است")
        st = state_of(name, a[0])
        buf = st["inbuf"]
        if len(buf) < 2 or buf[0:1] != b"#":
            err(name, "سرآیند binblock نیست")
        digit = buf[1:2].decode("latin-1")
        if digit == "0":
            err(name, "binblock نامعین #0 پشتیبانی نمی‌شود (D7)")
        if not digit.isdigit():
            err(name, "سرآیند binblock نادرست است")
        ndig = int(digit)
        if len(buf) < 2 + ndig:
            err(name, "سرآیند binblock ناقص است")
        size_txt = bytes(buf[2:2 + ndig]).decode("latin-1")
        if not size_txt.isdigit():
            err(name, "اندازهٔ binblock نادرست است")
        size = int(size_txt)
        start = 2 + ndig
        if len(buf) < start + size:
            err(name, "دادهٔ binblock ناقص است")
        payload = bytes(buf[start:start + size])
        del buf[:start + size]
        return row(decode(name, st, payload,
                          prec_of(name, a, 1)))

    def b_write_and_read(it, a):
        name = "writeAndRead"
        if not 2 <= len(a) <= 3:
            err(name, "writeAndRead(obj,data[,precision]) است")
        st = state_of(name, a[0])
        if st["cls"] != "spi":
            err(name, "writeAndRead برای spi است")
        vals = vec(name, a[1])
        prec = prec_of(name, a, 2)
        data = encode(name, st, vals, prec)
        st["written"] += len(data)
        # full-duplex loopback: MISO echoes MOSI (D6)
        return row(decode(name, st, data, prec))

    # ---------- configure / status ----------
    def b_configure_terminator(it, a):
        name = "configureTerminator"
        if not 2 <= len(a) <= 3:
            err(name, "configureTerminator(obj,term) است")
        st = state_of(name, a[0])
        if len(a) == 2:
            set_term(name, st, a[1], "both")
        else:
            set_term(name, st, a[1], "read")
            set_term(name, st, a[2], "write")
            if st["read_term"] != st["write_term"]:
                st["term_label"] = "custom"
        return obj(st)

    def b_configure_callback(it, a):
        name = "configureCallback"
        if len(a) < 2:
            err(name, "configureCallback(obj,mode,...) است")
        st = state_of(name, a[0])
        mode = text(name, a[1]).strip().lower()
        if mode not in ("off", "terminator", "byte"):
            err(name, "mode باید off/terminator/byte باشد")
        rest = list(a[2:])
        if mode == "byte":
            if not rest:
                err(name, "configureCallback(obj,'byte',"
                          "count,fcn) است")
            count = num(name, rest[0])
            if count < 1 or count != int(count):
                err(name, "count مثبت صحیح است")
            st["cb_count"] = int(count)
            rest = rest[1:]
        if rest:
            t = text_of(rest[0])
            st["cb_fcn"] = t if t is not None else "handle"
        st["cb_mode"] = mode
        return obj(st)

    def b_flush(it, a):
        name = "flush"
        if not 1 <= len(a) <= 2:
            err(name, "flush(obj[,'input'|'output']) است")
        st = state_of(name, a[0])
        which = text(name, a[1]).strip().lower() \
            if len(a) == 2 else "input"
        if which not in ("input", "output"):
            err(name, "flush فقط input/output است")
        if which == "input":
            st["inbuf"].clear()
        return one(len(st["inbuf"]))

    def b_visastatus(it, a):
        if len(a) != 1:
            err("visastatus", "visastatus(obj) است")
        return state_of("visastatus", a[0])["status"]

    def b_visatrigger(it, a):
        if len(a) != 1:
            err("visatrigger", "visatrigger(obj) است")
        st = state_of("visatrigger", a[0])
        st["triggers"] += 1
        return one(st["triggers"])

    def b_getpinstatus(it, a):
        if len(a) != 1:
            err("getpinstatus", "getpinstatus(obj) است")
        st = state_of("getpinstatus", a[0])
        if st["cls"] != "serialport":
            err("getpinstatus", "برای serialport است")
        # loopback plug: CTS follows RTS, DSR/DCD follow DTR
        f = {"ClearToSend": one(st["rts"]),
             "DataSetReady": one(st["dtr"]),
             "CarrierDetect": one(st["dtr"]),
             "RingIndicator": one(0)}
        return StructArray(list(f), [[f]])

    def set_pin(pin):
        def fn(it, a):
            name = "setDTR" if pin == "dtr" else "setRTS"
            if len(a) != 2:
                err(name, f"{name}(obj,value) است")
            st = state_of(name, a[0])
            if st["cls"] != "serialport":
                err(name, "برای serialport است")
            st[pin] = 1 if num(name, a[1]) else 0
            return one(st[pin])
        return fn

    def b_serialbreak(it, a):
        name = "serialbreak"
        if not 1 <= len(a) <= 2:
            err(name, "serialbreak(obj[,duration]) است")
        st = state_of(name, a[0])
        if st["cls"] != "serialport":
            err(name, "برای serialport است")
        if len(a) == 2 and num(name, a[1]) < 0:
            err(name, "duration نامنفی است")
        st["breaks"] += 1
        return one(st["breaks"])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("visadev", b_visadev,
        "v = visadev(resourceName)\nاتصال VISA می‌سازد.\n"
        "مثال: v=visadev('GPIB0::2::INSTR'); "
        "s=strcmp(v.Interface,'GPIB')", (-1, 1))
    reg("visadevlist", b_visadevlist,
        "list = visadevlist\nمنابع VISA را فهرست می‌کند.\n"
        "مثال: v=visadev('COM4'); s=numel(visadevlist())>=1",
        (0, 1))
    reg("visadevfind", lambda it, a: find_cls("visadev"),
        "objs = visadevfind\nاتصال‌های VISA را می‌یابد.\n"
        "مثال: v=visadev('COM5'); s=numel(visadevfind())>=1",
        (0, 1))
    reg("visastatus", b_visastatus,
        "status = visastatus(v)\nوضعیت منبع VISA است.\n"
        "مثال: v=visadev('COM6'); "
        "s=strcmp(visastatus(v),'open')", (1, 1))
    reg("visatrigger", b_visatrigger,
        "visatrigger(v)\nتریگر GPIB/VXI می‌فرستد.\n"
        "مثال: v=visadev('GPIB0::3::INSTR'); s=visatrigger(v)",
        (1, 1))
    reg("tcpclient", b_tcpclient,
        "t = tcpclient(address,port)\nکلاینت TCP/IP می‌سازد.\n"
        "مثال: t=tcpclient('127.0.0.1',502); s=t.Port", (-1, 1))
    reg("tcpserver", b_tcpserver,
        "t = tcpserver(address,port)\nسرور TCP/IP می‌سازد.\n"
        "مثال: t=tcpserver('127.0.0.1',4000); s=t.Port",
        (-1, 1))
    reg("tcpclientfind", lambda it, a: find_cls("tcpclient"),
        "objs = tcpclientfind\nکلاینت‌های TCP/IP را می‌یابد.\n"
        "مثال: t=tcpclient('127.0.0.1',503); "
        "s=numel(tcpclientfind())>=1", (0, 1))
    reg("udpport", b_udpport,
        "u = udpport\nسوکت UDP می‌سازد.\n"
        "مثال: u=udpport('LocalPort',9000); s=u.LocalPort",
        (-1, 1))
    reg("udpportfind", lambda it, a: find_cls("udpport"),
        "objs = udpportfind\nسوکت‌های UDP را می‌یابد.\n"
        "مثال: u=udpport(); s=numel(udpportfind())>=1", (0, 1))
    reg("serialport", b_serialport,
        "s = serialport(port,baudrate)\nاتصال سریال می‌سازد.\n"
        "مثال: p=serialport('COM3',9600); s=p.BaudRate",
        (-1, 1))
    reg("serialportlist", b_serialportlist,
        "list = serialportlist\nپورت‌های سریال را فهرست می‌کند.\n"
        "مثال: p=serialport('COM7',9600); "
        "s=numel(serialportlist())>=1", (0, 1))
    reg("serialportfind", lambda it, a: find_cls("serialport"),
        "objs = serialportfind\nاتصال‌های سریال را می‌یابد.\n"
        "مثال: p=serialport('COM8',9600); "
        "s=numel(serialportfind())>=1", (0, 1))
    reg("writeline", b_writeline,
        "writeline(obj,text)\nخط ASCII با terminator می‌نویسد.\n"
        "مثال: v=visadev('COM9'); s=writeline(v,'*RST')",
        (2, 1))
    reg("readline", b_readline,
        "data = readline(obj)\nخط ASCII تا terminator می‌خواند.\n"
        "مثال: v=visadev('COM10'); writeline(v,'HELLO'); "
        "s=strcmp(readline(v),'HELLO')", (1, 1))
    reg("write", b_write,
        "write(obj,data[,precision])\nدادهٔ باینری می‌نویسد.\n"
        "مثال: t=tcpclient('127.0.0.1',504); "
        "s=write(t,[1 2 3])", (-1, 1))
    reg("writebinblock", b_writebinblock,
        "writebinblock(obj,data[,precision])\nبلوک IEEE 488.2 "
        "می‌نویسد.\n"
        "مثال: v=visadev('COM11'); "
        "s=writebinblock(v,[1 2 3])", (-1, 1))
    reg("readbinblock", b_readbinblock,
        "data = readbinblock(obj[,precision])\nبلوک IEEE 488.2 "
        "می‌خواند.\n"
        "مثال: v=visadev('COM12'); writebinblock(v,[4 5]); "
        "d=readbinblock(v); s=d(2)", (-1, 1))
    reg("writeread", b_writeread,
        "data = writeread(obj,text)\nفرمان می‌نویسد و پاسخ "
        "می‌خواند.\n"
        "مثال: v=visadev('COM13'); "
        "s=numel(writeread(v,'*IDN?'))>0", (2, 1))
    reg("configureTerminator", b_configure_terminator,
        "configureTerminator(obj,term)\nterminator را می‌نشاند.\n"
        "مثال: v=visadev('COM14'); "
        "w=configureTerminator(v,'CR/LF'); "
        "s=strcmp(w.Terminator,'CR/LF')", (-1, 1))
    reg("configureCallback", b_configure_callback,
        "configureCallback(obj,mode,...)\nشرط callback را "
        "می‌نشاند.\n"
        "مثال: p=serialport('COM15',9600); "
        "w=configureCallback(p,'terminator','cb'); "
        "s=strcmp(w.BytesAvailableFcnMode,'terminator')",
        (-1, 1))
    reg("flush", b_flush,
        "flush(obj)\nبافرها را پاک می‌کند.\n"
        "مثال: v=visadev('COM16'); writeline(v,'X'); "
        "s=flush(v)", (-1, 1))
    reg("spi", b_spi,
        "s = spi(vendor,boardIndex,port)\nشیء SPI می‌سازد.\n"
        "مثال: d=spi('aardvark',0,0); "
        "s=strcmp(d.Vendor,'aardvark')", (3, 1))
    reg("i2c", b_i2c,
        "obj = i2c(vendor,boardIndex,remoteAddress)\nشیء I2C "
        "می‌سازد.\n"
        "مثال: d=i2c('Aardvark',0,'50h'); s=d.RemoteAddress",
        (3, 1))
    reg("aardvark", adapter("aardvark"),
        "a = aardvark\nاتصال آداپتور Aardvark می‌سازد.\n"
        "مثال: a=aardvark(); s=strcmp(a.InstrClass,'aardvark')",
        (-1, 1))
    reg("ni845x", adapter("ni845x"),
        "a = ni845x\nاتصال آداپتور NI USB-845x می‌سازد.\n"
        "مثال: a=ni845x(); s=strcmp(a.InstrClass,'ni845x')",
        (-1, 1))
    reg("device", b_device,
        "d = device(adapter,address)\nدستگاه پیرامونی I2C "
        "می‌سازد.\n"
        "مثال: a=aardvark(); d=device(a,80); "
        "s=d.RemoteAddress", (2, 1))
    reg("instrhwinfo", b_instrhwinfo,
        "info = instrhwinfo\nاطلاعات سخت‌افزار ابزار است.\n"
        "مثال: info=instrhwinfo(); s=info.NumObjects>=0",
        (-1, 1))
    reg("instrfind", lambda it, a: find_cls(None),
        "objs = instrfind\nشیءهای ابزار را می‌یابد.\n"
        "مثال: v=visadev('COM17'); s=numel(instrfind())>=1",
        (0, 1))
    reg("getpinstatus", b_getpinstatus,
        "pins = getpinstatus(obj)\nوضعیت پین‌های سریال است.\n"
        "مثال: p=serialport('COM18',9600); setRTS(p,1); "
        "s=getpinstatus(p).ClearToSend", (1, 1))
    reg("setDTR", set_pin("dtr"),
        "setDTR(obj,value)\nپین DTR سریال را می‌نشاند.\n"
        "مثال: p=serialport('COM19',9600); s=setDTR(p,1)",
        (2, 1))
    reg("setRTS", set_pin("rts"),
        "setRTS(obj,value)\nپین RTS سریال را می‌نشاند.\n"
        "مثال: p=serialport('COM20',9600); s=setRTS(p,1)",
        (2, 1))
    reg("serialbreak", b_serialbreak,
        "serialbreak(obj)\nسیگنال break سریال می‌فرستد.\n"
        "مثال: p=serialport('COM21',9600); s=serialbreak(p)",
        (-1, 1))
    reg("writeAndRead", b_write_and_read,
        "data = writeAndRead(obj,data)\nSPI تمام‌دوطرفه "
        "می‌نویسد و می‌خواند.\n"
        "مثال: d=spi('aardvark',0,0); "
        "r=writeAndRead(d,[3 0 0 0]); s=r(1)", (-1, 1))
    return S
