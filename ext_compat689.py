# -*- coding: utf-8 -*-
"""گام ۶۸۹ — سازگاری Instrument Control Toolbox: نقص‌های
D1 تا D8 گام ۶۸۶ (fuzz686-fa.md). ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz686؛ mr.py دست نخورد. ۵۱
override و ۱۶ نام تازه (icdevice و connect و disconnect و
invoke و propinfo و instrreset و instrfindall و
instrcallback و obj2mfile و visa و gpib و serial و tcpip و
udp و readasync و stopasync)؛ هر override هستهٔ گام ۶۸۶ را
صدا می‌زند یا درون آن را از closure می‌خواند تا سبد فازینگ
۶۸۶ صفر بماند. قراردادها از صفحات رسمی MathWorks در
fuzz686-fa.md و دانش مستند همان صفحات؛ هر جا حدس است
برچسب خورده.

D1 نیمه‌بسته: انتساب ویژگی (v.Terminator='CR' و ByteOrder
و Timeout و Tag و BaudRate و DataBits و StopBits و Parity
و FlowControl و BytesAvailableFcn*) با قلاب
_HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV حفظ شد) اعتبارسنجی
و به رجیستری همگام می‌شود و عکس تازه برمی‌گردد؛ ویژگی
خواندنی‌تنها خطا می‌دهد. get و set مقدار زنده می‌دهند و
class و isa و isvalid و properties و methods و fieldnames
و isobject روی شیء ابزار کار می‌کنند. خواندن مستقیم
v.NumBytesAvailable همچنان عکس لحظه‌ای است و سنجاق است،
چون قلاب خواندن فیلد در موتور نیست.
D2 نیمه‌بسته: read(obj,count[,precision]) خواندن باینری
خام است (precision شامل char و string) و روی ورودی
غیرابزار معنای datastore پیشین را دارد؛ fopen و fclose و
fprintf و fscanf و fread و fwrite روی شیءهای قدیمی و
icdevice کار می‌کنند و delete(obj) شیء را می‌بندد و از
رجیستری برمی‌دارد. echotcpip قدیمی سنجاق است.
D3 نیمه‌بسته: حمل‌ونقل واقعی محلی هست و میدان Transport
در هر عکس آن را آشکار می‌گوید: tcpserver روی سوکت واقعی
گوش می‌دهد و tcpclient هم‌نشانی به آن وصل می‌شود و بایت‌ها
از سوکت می‌گذرند و Connected زنده است؛ udpport سوکت UDP
واقعی می‌بندد و write(u,data,address,port) می‌فرستد (در سندباکس این VM
ارسال UDP بسته است و خطایش صریح برمی‌گردد)؛
serialport با مسیر /dev/... موجود فایل‌دستگیرهٔ واقعی
باز می‌کند (شاهد: جفت PTY). بقیه حلقهٔ بازگشتیِ آشکار است
و فهرست سخت‌افزار سیستم و اتصال بیرونی سنجاق است؛ هیچ
سخت‌افزار ساختگی ادعا نمی‌شود.
D4 نیمه‌بسته: visadevlist جدول است (ستون‌های ResourceName
و Interface و Status؛ مجموعهٔ ستون حدس برچسب‌خورده از
دانش مستند)، serialportlist آرایهٔ رشته‌ای است، خانوادهٔ
find و instrfind آرایهٔ ساختار شیء است نه سلول و
instrhwinfo میدان‌های ToolboxName و ToolboxVersion و
MATLABVersion را دارد (مقدار نسخه ناشناخته و تهی، عدد
ساخته نمی‌شود). خروجی عددی writeline و مانند آن ماند چون
سبد فازینگ ۶۸۶ همان را می‌سنجد و سنجاق است.
D5 نیمه‌بسته: callback واقعاً صدا زده می‌شود: شرط byte
با رسیدن شمار بایت و شرط terminator با آمدن terminator،
دستهٔ تابع با (obj,event) و نام تابع با call_named، و
CallbackCount و LastCallbackError در عکس و getpinstatus
دیده می‌شود؛ لبه‌ای است و با خالی‌شدن بافر از نو مسلح
می‌شود. Timeout اجرا می‌شود: readline و read و
readbinblock تا Timeout برای دادهٔ واقعی/حلقه‌ای
می‌پایند و سپس خطای timeout می‌دهند. ErrorFcn سنجاق است.
D6 نیمه‌بسته: icdevice و connect و disconnect و invoke و
propinfo و سازنده‌های قدیمی visa و gpib و serial و tcpip
و udp و instrreset و instrfindall و instrcallback و
obj2mfile و readasync و stopasync افزوده شد؛ spi و i2c و
device حافظهٔ حلقه‌ای خواندن/نوشتن دارند و writeAndRead
روی i2c و device هم هست و گزینه‌های سازندهٔ
InputBufferSize و OutputBufferSize و BytesAvailableFcn*
پذیرفته می‌شود. درایور IVI واقعی و بلوک Simulink و
modbus سنجاق است؛ invoke بی‌درایور فهرست تهی می‌دهد و
روش ناشناخته خطاست، روش ساختگی ساخته نمی‌شود.
D7 نیمه‌بسته: binblock نامعین #0<bytes><terminator>
خوانده می‌شود و precision char و string در read و write
هست و ByteOrder و Terminator پس از ساخت با انتساب و set
هم عوض می‌شوند. precision قدیمی bit8 سنجاق است.
D8 نیمه‌بسته: delete و instrreset رجیستری را پاک می‌کنند
و instrfindall حذف‌شده‌ها (tombstone) را هم می‌آورد و
isvalid پس از delete نادرست است و رویداد callback هست.
متد نقطه‌ای obj.readline مرز موتور ماند و سنجاق است.
"""
import os
import re
import socket
import struct as _struct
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
    multi_out = H["multi_out"]
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    CAT = "Instrument Control Toolbox"
    S = {}

    # ---- core internals of step 686, read from closures ----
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

    for _n in ("visadev tcpclient tcpserver udpport "
               "serialport spi i2c device writeline readline "
               "write writebinblock readbinblock writeread "
               "configureTerminator configureCallback flush "
               "getpinstatus visadevlist instrhwinfo").split():
        _collect(ORIG[_n])

    REG = CORE["REG"]
    core_obj = CORE["obj"]
    new_state = CORE["new_state"]
    set_term = CORE["set_term"]
    apply_common = CORE["apply_common"]
    encode = CORE["encode"]
    decode = CORE["decode"]
    feed = CORE["feed"]
    vec = CORE["vec"]
    prec_of = CORE["prec_of"]
    i2c_addr = CORE["i2c_addr"]
    FMT = CORE["FMT"]

    NET = {}      # InstrId -> transport dict (D3)
    CB = {}       # InstrId -> callback overlay (D5)
    TOMB = {}     # InstrId -> snapshot dict of deleted (D8)
    MEM = {}      # InstrId -> bytearray, spi/i2c/device (D6)
    ASYNC = set()
    LAST_IT = [None]
    LEGACY = ("visa", "gpib", "serial", "tcpip", "udp",
              "icdevice")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def row(vals):
        return np.array([list(vals)], dtype=float) \
            if vals else np.zeros((1, 0))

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

    # ---------- object identity / snapshot (D1) ----------
    def instr_id(v):
        if not isinstance(v, StructArray) or v.size != 1:
            return None
        d = v.data[0][0]
        if "InstrId" not in d or "InstrClass" not in d:
            return None
        try:
            return int(np.asarray(d["InstrId"], dtype=float)
                       .ravel()[0])
        except Exception:
            return None

    def is_instr(v):
        iid = instr_id(v)
        return iid is not None and (iid in REG or iid in TOMB)

    def st_of(name, v):
        iid = instr_id(v)
        if iid is None:
            err(name, "شیء ابزار لازم است")
        if iid in TOMB:
            err(name, "شیء ابزار حذف شده است (D8)")
        if iid not in REG:
            err(name, "شیء ابزار ناشناخته است")
        return REG[iid]

    def cb_of(st):
        return CB.setdefault(st["id"], {"fcn": None,
                                        "count": 0,
                                        "latch": False,
                                        "firing": False,
                                        "error": ""})

    def transport_of(st):
        net = NET.get(st["id"])
        return net["kind"] if net else "loopback"

    def snapshot(st):
        out = core_obj(st)
        d = out.data[0][0]
        cb = cb_of(st)
        fcn = cb["fcn"]
        extra = {
            "CallbackCount": one(cb["count"]),
            "BytesAvailableFcn": fcn if fcn is not None
            else "",
            "LastCallbackError": cb["error"],
            "Transport": transport_of(st),
        }
        if "Connected" not in d:
            net = NET.get(st["id"]) or {}
            extra["Connected"] = one(
                1 if net.get("conn") is not None
                or net.get("sock") is not None else 0)
        for k, v in extra.items():
            if k not in out.fields:
                out.fields.append(k)
            d[k] = v
        return out

    def wrap(struct):
        iid = instr_id(struct)
        if iid is not None and iid in REG:
            return snapshot(REG[iid])
        return struct

    # ---------- real local transport (D3) ----------
    def poll(it, st):
        """Recv whatever the real transport holds into inbuf."""
        if it is not None:
            LAST_IT[0] = it
        net = NET.get(st["id"])
        if not net:
            return 0
        got = 0
        try:
            if net["kind"] == "tcpserver":
                if net.get("conn") is None:
                    try:
                        conn, _addr = net["listen"].accept()
                        conn.setblocking(False)
                        net["conn"] = conn
                        st["props"]["Connected"] = 1.0
                    except (BlockingIOError, InterruptedError):
                        pass
                sock = net.get("conn")
            elif net["kind"] in ("tcpclient", "udp"):
                sock = net.get("sock")
            else:
                sock = None
            if sock is not None:
                while True:
                    try:
                        if net["kind"] == "udp":
                            data, addr = sock.recvfrom(65536)
                            net["peer"] = addr
                            net.setdefault("datagrams",
                                           []).append(data)
                        else:
                            data = sock.recv(65536)
                    except (BlockingIOError,
                            InterruptedError):
                        break
                    if not data:
                        break
                    st["inbuf"] += data
                    got += len(data)
            if net["kind"] == "serial":
                while True:
                    try:
                        data = os.read(net["fd"], 65536)
                    except (BlockingIOError,
                            InterruptedError):
                        break
                    except OSError:
                        break
                    if not data:
                        break
                    st["inbuf"] += data
                    got += len(data)
        except OSError:
            pass
        if got:
            maybe_fire(it, st)
        return got

    def send_bytes(name, st, data):
        """True if a real transport carried the bytes."""
        net = NET.get(st["id"])
        if not net:
            return False
        try:
            if net["kind"] == "tcpserver":
                if net.get("conn") is None:
                    err(name, "کلاینتی به tcpserver وصل نیست "
                              "(D3)")
                net["conn"].sendall(data)
            elif net["kind"] == "tcpclient":
                net["sock"].sendall(data)
            elif net["kind"] == "udp":
                peer = net.get("peer")
                if peer is None and \
                        st["props"].get("RemoteHost"):
                    peer = (st["props"]["RemoteHost"],
                            int(st["props"]["RemotePort"]))
                if peer is None:
                    return False
                net["sock"].sendto(data, peer)
            elif net["kind"] == "serial":
                os.write(net["fd"], data)
            else:
                return False
        except OSError as exc:
            err(name, f"ارسال واقعی شکست خورد: {exc} (D3)")
        st["written"] += len(data)
        return True

    def close_net(st):
        net = NET.pop(st["id"], None)
        if not net:
            return
        for key in ("conn", "listen", "sock"):
            sock = net.get(key)
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        if net.get("fd") is not None:
            try:
                os.close(net["fd"])
            except OSError:
                pass

    # ---------- callback firing (D5) ----------
    def maybe_fire(it, st):
        cb = cb_of(st)
        mode = st["cb_mode"]
        if mode == "byte":
            cond = len(st["inbuf"]) >= st["cb_count"]
        elif mode == "terminator":
            cond = st["read_term"] in bytes(st["inbuf"])
        else:
            cond = False
        if not cond:
            cb["latch"] = False
            return
        if cb["latch"] or cb["firing"] or cb["fcn"] is None:
            return
        cb["latch"] = True
        cb["count"] += 1
        runner = it if it is not None else LAST_IT[0]
        event = StructArray(
            ["Type", "NumBytesAvailable"],
            [[{"Type": "BytesAvailable",
               "NumBytesAvailable": one(len(st["inbuf"]))}]])
        cb["firing"] = True
        try:
            if is_handle(cb["fcn"]):
                if runner is None:
                    raise EvalError("callback: مفسر نیست")
                runner.call_handle(cb["fcn"],
                                   [snapshot(st), event], 0)
            elif isinstance(cb["fcn"], str) and cb["fcn"]:
                if runner is None:
                    raise EvalError("callback: مفسر نیست")
                runner.call_named(cb["fcn"],
                                  [snapshot(st), event], 0)
        except Exception as exc:  # recorded, never hidden
            cb["error"] = str(exc)
        finally:
            cb["firing"] = False
        # callback may have drained the buffer: re-arm
        if mode == "byte" and \
                len(st["inbuf"]) < st["cb_count"]:
            cb["latch"] = False
        if mode == "terminator" and \
                st["read_term"] not in bytes(st["inbuf"]):
            cb["latch"] = False

    def wait_for(it, st, predicate):
        """Poll until predicate() or the Timeout expires (D5)."""
        poll(it, st)
        if predicate():
            return True
        timeout = st["timeout"]
        if timeout <= 0:
            return False
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            time.sleep(0.005)
            poll(it, st)
            if predicate():
                return True
        return predicate()

    # ---------- constructor option overlay (D6) ----------
    EXTRA_OPTS = ("inputbuffersize", "outputbuffersize",
                  "bytesavailablefcnmode",
                  "bytesavailablefcncount",
                  "bytesavailablefcn", "eosmode")

    def extract_extra(name, args, start):
        rest = list(args[start:])
        if len(rest) % 2 or not rest:
            return list(args), {}
        head, extra = list(args[:start]), {}
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is not None and \
                    key.strip().lower() in EXTRA_OPTS:
                extra[key.strip().lower()] = rest[i + 1]
            else:
                head += [rest[i], rest[i + 1]]
        return head, extra

    def apply_extra(name, st, extra):
        for key, v in extra.items():
            if key in ("inputbuffersize", "outputbuffersize"):
                n = num(name, v)
                if n < 1 or n != int(n):
                    err(name, f"{key} صحیح مثبت است")
                st["props"]["InputBufferSize" if key.startswith(
                    "input") else "OutputBufferSize"] = float(n)
            elif key == "bytesavailablefcnmode":
                mode = text(name, v).strip().lower()
                if mode not in ("off", "terminator", "byte"):
                    err(name, "BytesAvailableFcnMode نادرست است")
                st["cb_mode"] = mode
            elif key == "bytesavailablefcncount":
                n = num(name, v)
                if n < 1 or n != int(n):
                    err(name, "BytesAvailableFcnCount مثبت است")
                st["cb_count"] = int(n)
            elif key == "bytesavailablefcn":
                cb_of(st)["fcn"] = v if is_handle(v) else \
                    text(name, v)
            elif key == "eosmode":
                st["props"]["EOSMode"] = text(name, v)

    def make_constructor(name, start, setup=None):
        def fn(it, a):
            LAST_IT[0] = it
            args, extra = extract_extra(name, a, start)
            out = ORIG[name](it, args)
            st = REG[instr_id(out)]
            apply_extra(name, st, extra)
            if setup is not None:
                setup(it, st)
            return snapshot(st)
        return fn

    def setup_tcpserver(it, st):
        addr = st["props"].get("Address", "0.0.0.0")
        port = int(st["props"].get("Port", 0))
        try:
            sock = socket.socket(socket.AF_INET,
                                 socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET,
                            socket.SO_REUSEADDR, 1)
            sock.bind((addr, port))
            sock.listen(4)
            sock.setblocking(False)
        except OSError:
            return  # Transport stays 'loopback', shown in obj
        st["props"]["Port"] = float(sock.getsockname()[1])
        NET[st["id"]] = {"kind": "tcpserver",
                         "listen": sock, "conn": None}

    def setup_tcpclient(it, st):
        addr = st["props"].get("Address", "")
        port = int(st["props"].get("Port", 0))
        if addr not in ("127.0.0.1", "localhost", "::1"):
            return
        for sid, net in list(NET.items()):
            if net["kind"] != "tcpserver":
                continue
            server = REG.get(sid)
            if server is None or \
                    int(server["props"].get("Port", -1)) != port:
                continue
            try:
                sock = socket.create_connection(
                    ("127.0.0.1", port), timeout=2)
                sock.setblocking(False)
            except OSError:
                return
            NET[st["id"]] = {"kind": "tcpclient",
                             "sock": sock, "peer": sid}
            poll(it, server)  # accept the pending connection
            return

    def setup_udpport(it, st):
        host = st["props"].get("LocalHost", "0.0.0.0")
        port = int(st["props"].get("LocalPort", 0))
        try:
            sock = socket.socket(socket.AF_INET,
                                 socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET,
                            socket.SO_REUSEADDR, 1)
            sock.bind((host, port))
            sock.setblocking(False)
        except OSError:
            return
        st["props"]["LocalPort"] = float(
            sock.getsockname()[1])
        NET[st["id"]] = {"kind": "udp", "sock": sock,
                         "peer": None, "datagrams": []}

    def setup_serialport(it, st):
        port = st["props"].get("Port", "")
        if not (isinstance(port, str)
                and port.startswith("/dev/")
                and os.path.exists(port)):
            return
        try:
            fd = os.open(port, os.O_RDWR | os.O_NONBLOCK
                         | os.O_NOCTTY)
        except OSError as exc:
            err("serialport",
                f"پورت واقعی {port} باز نشد: {exc} (D3)")
        try:
            import termios
            attrs = termios.tcgetattr(fd)
            attrs[0] = attrs[1] = attrs[3] = 0
            attrs[2] |= termios.CLOCAL | termios.CREAD
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
        except Exception:
            pass
        NET[st["id"]] = {"kind": "serial", "fd": fd}

    # ---------- property write sync (D1) ----------
    READ_ONLY = {
        "InstrId", "InstrClass", "NumBytesAvailable",
        "NumBytesWritten", "Status", "ResourceName",
        "Interface", "BoardIndex", "PrimaryAddress",
        "Address", "Port", "LocalHost", "LocalPort",
        "Vendor", "RemoteAddress", "Adapter", "SerialNumber",
        "Connected", "CallbackCount", "Transport", "Driver",
        "LastCallbackError",
    }

    def set_property(name, st, prop, v):
        if prop in READ_ONLY:
            err(name, f"ویژگی {prop} خواندنی‌تنهاست (D1)")
        if prop in ("Terminator", "ByteOrder", "Timeout",
                    "Tag"):
            apply_common(name, st, [prop, v])
        elif prop == "BaudRate":
            if st["cls"] not in ("serialport", "serial"):
                err(name, "BaudRate برای سریال است")
            baud = num(name, v)
            if baud <= 0:
                err(name, "BaudRate مثبت است")
            st["props"]["BaudRate"] = baud
        elif prop == "DataBits":
            d = num(name, v)
            if d not in (5, 6, 7, 8):
                err(name, "DataBits از ۵ تا ۸ است")
            st["props"]["DataBits"] = d
        elif prop == "StopBits":
            s = num(name, v)
            if s not in (1, 1.5, 2):
                err(name, "StopBits برابر ۱ یا ۱٫۵ یا ۲")
            st["props"]["StopBits"] = s
        elif prop == "Parity":
            p = text(name, v).strip().lower()
            if p not in ("none", "odd", "even", "mark",
                         "space"):
                err(name, "Parity ناشناخته است")
            st["props"]["Parity"] = p
        elif prop == "FlowControl":
            fc = text(name, v).strip().lower()
            if fc not in ("none", "hardware", "software"):
                err(name, "FlowControl ناشناخته است")
            st["props"]["FlowControl"] = fc
        elif prop in ("InputBufferSize", "OutputBufferSize"):
            apply_extra(name, st, {prop.lower(): v})
        elif prop == "BytesAvailableFcnMode":
            apply_extra(name, st,
                        {"bytesavailablefcnmode": v})
        elif prop == "BytesAvailableFcnCount":
            apply_extra(name, st,
                        {"bytesavailablefcncount": v})
        elif prop == "BytesAvailableFcn":
            cb_of(st)["fcn"] = v if is_handle(v) else \
                text(name, v)
            cb_of(st)["latch"] = False
        elif prop == "EOSMode":
            st["props"]["EOSMode"] = text(name, v)
        else:
            err(name, f"ویژگی ناشناخته {prop} (D1)")

    def assign_hook(value, prop, val):
        iid = instr_id(value)
        if iid is not None and iid in REG:
            st = REG[iid]
            set_property("set", st, prop, val)
            maybe_fire(LAST_IT[0], st)
            return snapshot(st)
        if PREV_ASSIGN is not None:
            return PREV_ASSIGN(value, prop, val)
        return None

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- generic protocol overrides (D1/D2) ----------
    def b_get(it, a):
        if a and is_instr(a[0]):
            st = st_of("get", a[0])
            poll(it, st)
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
        return ORIG["get"](it, a)

    def b_set(it, a):
        if a and is_instr(a[0]):
            st = st_of("set", a[0])
            if len(a) == 1:
                names = [f for f in snapshot(st).fields
                         if f not in READ_ONLY]
                return CellArray([[n] for n in names])
            if len(a) % 2 == 0:
                err("set", "set(obj,Name,Value,...) است")
            for i in range(1, len(a), 2):
                set_property("set", st,
                             text("set", a[i]).strip(),
                             a[i + 1])
            maybe_fire(it, st)
            return snapshot(st)
        return ORIG["set"](it, a)

    def b_class(it, a):
        if a and is_instr(a[0]):
            return a[0].data[0][0]["InstrClass"]
        return ORIG["class"](it, a)

    def b_isa(it, a):
        if a and is_instr(a[0]) and len(a) == 2:
            want = text("isa", a[1]).strip()
            cls = a[0].data[0][0]["InstrClass"]
            # 'handle' superclass: guess from documented
            # handle semantics of instrument objects
            return one(1 if want in (cls, "handle") else 0)
        return ORIG["isa"](it, a)

    def b_isvalid(it, a):
        if a and instr_id(a[0]) is not None:
            return one(1 if instr_id(a[0]) in REG else 0)
        return ORIG["isvalid"](it, a)

    def b_isobject(it, a):
        if a and is_instr(a[0]):
            return one(1)
        return ORIG["isobject"](it, a)

    METHODS = {
        "base": ["read", "write", "readline", "writeline",
                 "writeread", "readbinblock", "writebinblock",
                 "configureTerminator", "configureCallback",
                 "flush", "delete"],
        "serialport": ["getpinstatus", "setDTR", "setRTS",
                       "serialbreak"],
        "serial": ["getpinstatus", "setDTR", "setRTS",
                   "serialbreak", "fopen", "fclose", "fprintf",
                   "fscanf", "fread", "fwrite"],
        "visadev": ["visastatus", "visatrigger"],
        "visa": ["fopen", "fclose", "fprintf", "fscanf",
                 "fread", "fwrite"],
        "gpib": ["fopen", "fclose", "fprintf", "fscanf"],
        "tcpip": ["fopen", "fclose", "fprintf", "fscanf"],
        "udp": ["fopen", "fclose", "fprintf", "fscanf"],
        "spi": ["writeAndRead"],
        "i2c": ["writeAndRead"],
        "device": ["writeAndRead"],
        "icdevice": ["connect", "disconnect", "invoke",
                     "propinfo"],
    }

    def b_properties(it, a):
        if a and is_instr(a[0]):
            st = st_of("properties", a[0])
            names = [f for f in snapshot(st).fields
                     if f not in ("InstrId", "InstrClass")]
            return CellArray([[n] for n in names])
        return ORIG["properties"](it, a)

    def b_methods(it, a):
        if a and is_instr(a[0]):
            cls = a[0].data[0][0]["InstrClass"]
            names = [cls] + METHODS["base"] + \
                METHODS.get(cls, [])
            return CellArray([[n] for n in names])
        return ORIG["methods"](it, a)

    def b_fieldnames(it, a):
        if a and is_instr(a[0]):
            st = st_of("fieldnames", a[0])
            names = [f for f in snapshot(st).fields
                     if f not in ("InstrId", "InstrClass")]
            return CellArray([[n] for n in names])
        return ORIG["fieldnames"](it, a)

    def delete_one(st):
        close_net(st)
        st["status"] = "closed"
        snap = snapshot(st)
        TOMB[st["id"]] = snap.data[0][0]
        REG.pop(st["id"], None)
        ASYNC.discard(st["id"])

    def b_delete(it, a):
        if a and all(is_instr(x) for x in a):
            for x in a:
                delete_one(st_of("delete", x))
            return one(1)
        return ORIG["delete"](it, a)

    def b_fopen(it, a):
        if a and is_instr(a[0]):
            st = st_of("fopen", a[0])
            if st["cls"] not in LEGACY:
                err("fopen", "fopen برای شیءهای قدیمی و "
                             "icdevice است؛ شیء نو با delete "
                             "بسته می‌شود (D2)")
            st["status"] = "open"
            return snapshot(st)
        return ORIG["fopen"](it, a)

    def b_fclose(it, a):
        if a and is_instr(a[0]):
            st = st_of("fclose", a[0])
            if st["cls"] not in LEGACY:
                err("fclose", "fclose برای شیءهای قدیمی و "
                              "icdevice است (D2)")
            st["status"] = "closed"
            return one(0)
        return ORIG["fclose"](it, a)

    # ---------- binary read/write (D2/D7) ----------
    def prec_size(prec):
        return _struct.calcsize(FMT[prec][0]) \
            if prec in FMT else 1

    def decode_any(name, st, data, prec):
        if prec in ("char", "string"):
            return data.decode("latin-1")
        return row(decode(name, st, data, prec))

    def encode_any(name, st, v, prec):
        if prec in ("char", "string"):
            t = text_of(v)
            if t is not None:
                return t.encode("latin-1")
            return bytes(int(x) % 256 for x in vec(name, v))
        return encode(name, st, vec(name, v), prec)

    def mem_read(name, st, count, prec):
        data = bytes(MEM.get(st["id"], bytearray()))
        size = prec_size(prec)
        need = count * size
        data = data[:need].ljust(need, b"\x00")
        return decode_any(name, st, data, prec)

    def b_read(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["read"](it, a)
        name = "read"
        st = st_of(name, a[0])
        prec = prec_of(name, a, 2)
        if prec not in FMT and prec not in ("char", "string"):
            err(name, f"precision ناشناخته {prec}")
        if st["cls"] in ("spi", "i2c", "device"):
            count = int(num(name, a[1])) if len(a) > 1 else 1
            return mem_read(name, st, count, prec)
        poll(it, st)
        net = NET.get(st["id"]) or {}
        if net.get("datagrams") and \
                st["props"].get("DatagramTerminateMode") == "on":
            data = net["datagrams"].pop(0)
            del st["inbuf"][:len(data)]
            return decode_any(name, st, data, prec)
        if len(a) < 2:
            data = bytes(st["inbuf"])
            st["inbuf"].clear()
            maybe_fire(it, st)
            return decode_any(name, st, data, prec)
        count = num(name, a[1])
        if count < 0 or (count != int(count)
                         and count != float("inf")):
            err(name, "count صحیح نامنفی است")
        size = prec_size(prec)
        if count == float("inf"):
            wait_for(it, st, lambda: False)
            take = len(st["inbuf"]) // size * size
        else:
            need = int(count) * size
            wait_for(it, st,
                     lambda: len(st["inbuf"]) >= need)
            take = min(need, len(st["inbuf"]) // size * size)
        data = bytes(st["inbuf"][:take])
        del st["inbuf"][:take]
        maybe_fire(it, st)
        return decode_any(name, st, data, prec)

    def b_write(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["write"](it, a)
        name = "write"
        st = st_of(name, a[0])
        if len(a) == 4:
            # write(udpObj,data,address,port): real UDP (D3)
            if st["cls"] not in ("udpport", "udp"):
                err(name, "write چهارآرگومانی برای UDP است")
            data = encode_any(name, st, a[1], "uint8")
            net = NET.get(st["id"])
            if not net or net["kind"] != "udp":
                err(name, "سوکت UDP واقعی نیست (D3)")
            try:
                net["sock"].sendto(
                    data, (text(name, a[2]),
                           int(num(name, a[3]))))
            except OSError as exc:
                err(name, f"ارسال UDP شکست خورد: {exc} (D3)")
            st["written"] += len(data)
            return one(len(data))
        if not 2 <= len(a) <= 3:
            err(name, "write(obj,data[,precision]) است")
        prec = prec_of(name, a, 2)
        if st["cls"] in ("spi", "i2c", "device"):
            data = encode_any(name, st, a[1], prec)
            MEM[st["id"]] = bytearray(data)
            st["written"] += len(data)
            return one(len(data))
        if st["cls"] in ("aardvark", "ni845x"):
            err(name, "write روی آداپتور نیست؛ device بساز (D6)")
        if NET.get(st["id"]):
            data = encode_any(name, st, a[1], prec)
            send_bytes(name, st, data)
            return one(len(data))
        if prec in ("char", "string"):
            data = encode_any(name, st, a[1], prec)
            feed(st, data)
            maybe_fire(it, st)
            return one(len(data))
        out = ORIG["write"](it, a)
        maybe_fire(it, st)
        return out

    def b_writeline(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["writeline"](it, a)
        st = st_of("writeline", a[0])
        if NET.get(st["id"]):
            line = text("writeline", a[1]) \
                if len(a) == 2 else err(
                    "writeline", "writeline(obj,text) است")
            data = line.encode("latin-1") + st["write_term"]
            send_bytes("writeline", st, data)
            return one(len(data))
        out = ORIG["writeline"](it, a)
        maybe_fire(it, st)
        return out

    def do_readline_wait(it, name, st):
        ok = wait_for(it, st,
                      lambda: st["read_term"]
                      in bytes(st["inbuf"]))
        if not ok:
            err(name, "terminator در بافر نیست؛ timeout (D5)")
        idx = st["inbuf"].find(st["read_term"])
        line = bytes(st["inbuf"][:idx]).decode("latin-1")
        del st["inbuf"][:idx + len(st["read_term"])]
        maybe_fire(it, st)
        return line

    def b_readline(it, a):
        if len(a) != 1 or not is_instr(a[0]):
            return ORIG["readline"](it, a)
        return do_readline_wait(it, "readline",
                                st_of("readline", a[0]))

    def b_writeread(it, a):
        if len(a) != 2 or not is_instr(a[0]):
            return ORIG["writeread"](it, a)
        st = st_of("writeread", a[0])
        b_writeline(it, a)
        return do_readline_wait(it, "writeread", st)

    def b_writebinblock(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["writebinblock"](it, a)
        st = st_of("writebinblock", a[0])
        if NET.get(st["id"]):
            prec = prec_of("writebinblock", a, 2)
            payload = encode_any("writebinblock", st,
                                 a[1], prec)
            size = str(len(payload))
            header = ("#" + str(len(size)) + size).encode()
            send_bytes("writebinblock", st, header + payload)
            return one(len(header) + len(payload))
        out = ORIG["writebinblock"](it, a)
        maybe_fire(it, st)
        return out

    def parse_binblock(st):
        """(payload,total) or None if incomplete (D7)."""
        buf = st["inbuf"]
        if len(buf) < 2:
            return None
        if buf[0:1] != b"#":
            err("readbinblock", "سرآیند binblock نیست")
        digit = buf[1:2].decode("latin-1")
        if digit == "0":
            # indefinite-length: #0<bytes><terminator>
            idx = bytes(buf).find(st["read_term"], 2)
            if idx < 0:
                return None
            return (bytes(buf[2:idx]),
                    idx + len(st["read_term"]))
        if not digit.isdigit():
            err("readbinblock", "سرآیند binblock نادرست است")
        ndig = int(digit)
        if len(buf) < 2 + ndig:
            return None
        size_txt = bytes(buf[2:2 + ndig]).decode("latin-1")
        if not size_txt.isdigit():
            err("readbinblock", "اندازهٔ binblock نادرست است")
        size = int(size_txt)
        start = 2 + ndig
        if len(buf) < start + size:
            return None
        return bytes(buf[start:start + size]), start + size

    def b_readbinblock(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["readbinblock"](it, a)
        st = st_of("readbinblock", a[0])
        prec = prec_of("readbinblock", a, 1)
        holder = {}

        def ready():
            parsed = parse_binblock(st)
            if parsed is not None:
                holder["parsed"] = parsed
            return parsed is not None

        if not wait_for(it, st, ready):
            err("readbinblock",
                "دادهٔ binblock کامل نیست؛ timeout (D5/D7)")
        payload, total = holder["parsed"]
        del st["inbuf"][:total]
        maybe_fire(it, st)
        return decode_any("readbinblock", st, payload, prec)

    def b_write_and_read(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["writeAndRead"](it, a)
        st = st_of("writeAndRead", a[0])
        if st["cls"] == "spi":
            return ORIG["writeAndRead"](it, a)
        if st["cls"] in ("i2c", "device"):
            prec = prec_of("writeAndRead", a, 2)
            data = encode_any("writeAndRead", st, a[1], prec)
            MEM[st["id"]] = bytearray(data)
            st["written"] += len(data)
            return decode_any("writeAndRead", st, data, prec)
        err("writeAndRead", "برای spi و i2c و device است (D6)")

    # ---------- legacy file-style IO (D2) ----------
    def b_fprintf(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["fprintf"](it, a)
        st = st_of("fprintf", a[0])
        if len(a) < 2:
            err("fprintf", "fprintf(obj,format,...) است")
        rendered = ORIG["sprintf"](it, list(a[1:]))
        if not isinstance(rendered, str):
            rendered = str(rendered)
        data = rendered.encode("latin-1")
        # terminator appended when absent: guess from
        # documented legacy fprintf behaviour
        if not data.endswith(st["write_term"]):
            data += st["write_term"]
        if NET.get(st["id"]):
            send_bytes("fprintf", st, data)
        else:
            body = data[:-len(st["write_term"])] \
                if data.endswith(st["write_term"]) else data
            st["inbuf"] += body + st["read_term"]
            st["written"] += len(data)
            maybe_fire(it, st)
        return one(len(data))

    def b_fscanf(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["fscanf"](it, a)
        st = st_of("fscanf", a[0])
        if len(a) < 2:
            err("fscanf", "fscanf(obj,format) است")
        fmt = text("fscanf", a[1])
        wait_for(it, st,
                 lambda: st["read_term"]
                 in bytes(st["inbuf"]) or len(st["inbuf"]) > 0)
        buf = bytes(st["inbuf"]).decode("latin-1")
        tokens = re.findall(r"%[-+ 0-9.]*[dfgesc%]", fmt)
        pattern, kinds = "", []
        pos = 0
        for tok in tokens:
            lit = fmt[pos:fmt.index(tok, pos)]
            pattern += re.escape(lit)
            pos = fmt.index(tok, pos) + len(tok)
            kind = tok[-1]
            if kind == "%":
                pattern += "%"
            elif kind in "dfge":
                pattern += r"\s*([-+0-9.eE]+)"
                kinds.append("num")
            elif kind == "s":
                pattern += r"\s*(\S+)"
                kinds.append("str")
            else:
                pattern += r"(.)"
                kinds.append("str")
        pattern += re.escape(fmt[pos:])
        m = re.match(pattern, buf)
        if not m:
            return multi_out(it, [np.zeros((0, 0)), one(0)])
        consumed = m.end()
        rest = buf[consumed:]
        term = st["read_term"].decode("latin-1")
        if rest.startswith(term):
            consumed += len(term)
        del st["inbuf"][:consumed]
        vals = [float(g) if k == "num" else g
                for g, k in zip(m.groups(), kinds)]
        if vals and all(isinstance(v, float) for v in vals):
            out = np.array([[v] for v in vals], dtype=float)
        elif len(vals) == 1:
            out = vals[0]
        else:
            out = CellArray([vals])
        maybe_fire(it, st)
        return multi_out(it, [out, one(len(vals))])

    def b_fread(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["fread"](it, a)
        st = st_of("fread", a[0])
        prec = prec_of("fread", a, 2)
        count = 1
        if len(a) > 1:
            arr = np.asarray(as_array(a[1]), dtype=float)
            count = int(arr.prod()) if arr.size else 1
        data = b_read(it, [a[0], one(count),
                           prec])
        if isinstance(data, str):
            out, n = data, len(data)
        else:
            vals = np.asarray(data, dtype=float).ravel()
            out, n = vals.reshape(-1, 1), vals.size
        return multi_out(it, [out, one(n)])

    def b_fwrite(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["fwrite"](it, a)
        return b_write(it, a)

    # ---------- configure / status / pins ----------
    def b_configure_terminator(it, a):
        out = ORIG["configureTerminator"](it, a)
        return wrap(out)

    def b_configure_callback(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["configureCallback"](it, a)
        st = st_of("configureCallback", a[0])
        # locate the callback argument before core stores it
        fcn = None
        if len(a) >= 2:
            mode = (text_of(a[1]) or "").strip().lower()
            if mode == "byte" and len(a) >= 4:
                fcn = a[3]
            elif mode == "terminator" and len(a) >= 3:
                fcn = a[2]
        out = ORIG["configureCallback"](it, a)
        if fcn is not None:
            cb = cb_of(st)
            cb["fcn"] = fcn if is_handle(fcn) else \
                (text_of(fcn) or "")
            cb["latch"] = False
        maybe_fire(it, st)
        return snapshot(st)

    def b_flush(it, a):
        if a and is_instr(a[0]):
            poll(it, st_of("flush", a[0]))
        out = ORIG["flush"](it, a)
        if a and is_instr(a[0]):
            maybe_fire(it, st_of("flush", a[0]))
        return out

    def b_visastatus(it, a):
        if a and is_instr(a[0]):
            poll(it, st_of("visastatus", a[0]))
        return ORIG["visastatus"](it, a)

    def pin_ioctl(st, pin, value=None):
        net = NET.get(st["id"]) or {}
        if net.get("kind") != "serial":
            return None
        try:
            import fcntl
            import termios
            if value is None:
                packed = fcntl.ioctl(net["fd"],
                                     termios.TIOCMGET,
                                     _struct.pack("I", 0))
                bits = _struct.unpack("I", packed)[0]
                return bits
            bits = pin_ioctl(st, pin)
            flag = {"dtr": termios.TIOCM_DTR,
                    "rts": termios.TIOCM_RTS}[pin]
            bits = bits | flag if value else bits & ~flag
            fcntl.ioctl(net["fd"], termios.TIOCMSET,
                        _struct.pack("I", bits))
            return bits
        except Exception:
            return None

    def b_getpinstatus(it, a):
        if not a or not is_instr(a[0]):
            return ORIG["getpinstatus"](it, a)
        st = st_of("getpinstatus", a[0])
        if st["cls"] in ("serialport", "serial"):
            poll(it, st)
            bits = pin_ioctl(st, None)
            if bits is not None:
                import termios
                f = {
                    "ClearToSend": one(
                        1 if bits & termios.TIOCM_CTS else 0),
                    "DataSetReady": one(
                        1 if bits & termios.TIOCM_DSR else 0),
                    "CarrierDetect": one(
                        1 if bits & termios.TIOCM_CD else 0),
                    "RingIndicator": one(
                        1 if bits & termios.TIOCM_RI else 0),
                    "CallbackCount": one(cb_of(st)["count"]),
                }
                return StructArray(list(f), [[f]])
            # core logic keys on cls serialport; legacy
            # serial shares the loopback pin model
            saved = st["cls"]
            st["cls"] = "serialport"
            try:
                out = ORIG["getpinstatus"](it, a)
            finally:
                st["cls"] = saved
            d = out.data[0][0]
            out.fields.append("CallbackCount")
            d["CallbackCount"] = one(cb_of(st)["count"])
            return out
        return ORIG["getpinstatus"](it, a)

    def make_set_pin(name, pin):
        def fn(it, a):
            if a and is_instr(a[0]):
                st = st_of(name, a[0])
                if st["cls"] == "serial":
                    saved = st["cls"]
                    st["cls"] = "serialport"
                    try:
                        out = ORIG[name](it, a)
                    finally:
                        st["cls"] = saved
                    pin_ioctl(st, pin, st[pin])
                    return out
                out = ORIG[name](it, a)
                pin_ioctl(st, pin, st[pin])
                return out
            return ORIG[name](it, a)
        return fn

    def b_serialbreak(it, a):
        if a and is_instr(a[0]) and \
                st_of("serialbreak", a[0])["cls"] == "serial":
            st = st_of("serialbreak", a[0])
            st["cls"] = "serialport"
            try:
                return ORIG["serialbreak"](it, a)
            finally:
                st["cls"] = "serial"
        return ORIG["serialbreak"](it, a)

    def b_visatrigger(it, a):
        return ORIG["visatrigger"](it, a)

    # ---------- discovery output shapes (D4) ----------
    def find_struct(classes, include_tomb=False):
        snaps = []
        for st in REG.values():
            if classes is None or st["cls"] in classes:
                snaps.append(snapshot(st).data[0][0])
        if include_tomb:
            for d in TOMB.values():
                if classes is None or \
                        d.get("InstrClass") in classes:
                    snaps.append(d)
        if not snaps:
            return StructArray(["InstrClass", "InstrId"], [[]])
        fields = []
        for d in snaps:
            for k in d:
                if k not in fields:
                    fields.append(k)
        rows = [{k: d.get(k, np.zeros((0, 0)))
                 for k in fields} for d in snaps]
        return StructArray(fields, [rows])

    def b_visadevlist(it, a):
        rows = [st for st in REG.values()
                if st["cls"] in ("visadev", "visa", "gpib")]
        names = ["ResourceName", "Interface", "Status"]
        cols = []
        for key in names:
            vals = [[st["props"].get(key, st["status"]
                                     if key == "Status"
                                     else "")]
                    for st in rows]
            cols.append(CellArray(vals) if vals
                        else CellArray([]))
        return TableArray(names, cols)

    def b_serialportlist(it, a):
        if a and (text_of(a[0]) or "").strip().lower() \
                == "available":
            # real system scan, honest subset (D3)
            found = []
            if os.path.isdir("/dev"):
                for fn in sorted(os.listdir("/dev")):
                    if re.match(r"tty(S|USB|ACM)\d+$", fn):
                        found.append("/dev/" + fn)
            return StringArray([[p] for p in found]) \
                if found else StringArray([])
        names = [st["props"].get("Port", "")
                 for st in REG.values()
                 if st["cls"] in ("serialport", "serial")]
        return StringArray([[n] for n in names]) \
            if names else StringArray([])

    def b_instrhwinfo(it, a):
        out = ORIG["instrhwinfo"](it, a)
        d = out.data[0][0]
        for k, v in (("ToolboxName",
                      "Instrument Control Toolbox"),
                     ("ToolboxVersion", ""),
                     ("MATLABVersion", "")):
            if k not in out.fields:
                out.fields.append(k)
            d[k] = v
        return out

    # ---------- new names (D6/D8) ----------
    def legacy_from(struct, cls, extra_props):
        st = REG[instr_id(struct)]
        st["cls"] = cls
        st["props"].update(extra_props)
        st["status"] = "closed"
        return st

    def b_visa(it, a):
        if len(a) != 2:
            err("visa", "visa(vendor,resourceName) است")
        vendor = text("visa", a[0])
        out = ORIG["visadev"](it, [a[1]])
        st = legacy_from(out, "visa", {"Vendor": vendor})
        return snapshot(st)

    def b_gpib(it, a):
        if len(a) != 3:
            err("gpib", "gpib(vendor,boardIndex,address) است")
        vendor = text("gpib", a[0])
        board = int(num("gpib", a[1]))
        addr = int(num("gpib", a[2]))
        out = ORIG["visadev"](
            it, [f"GPIB{board}::{addr}::INSTR"])
        st = legacy_from(out, "gpib", {"Vendor": vendor})
        return snapshot(st)

    def b_serial(it, a):
        if not a:
            err("serial", "serial(port[,Name,Value]) است")
        args = list(a)
        if len(args) == 1:
            args = [args[0], one(9600)]
        elif text_of(args[1]) is not None:
            args = [args[0], one(9600)] + args[1:]
        out = make_constructor("serialport", 2,
                               setup_serialport)(it, args)
        st = legacy_from(out, "serial", {})
        return snapshot(st)

    def b_tcpip(it, a):
        if len(a) < 2:
            err("tcpip", "tcpip(address,port) است")
        out = make_constructor("tcpclient", 2,
                               setup_tcpclient)(it, a)
        st = legacy_from(out, "tcpip", {})
        return snapshot(st)

    def b_udp(it, a):
        if len(a) < 2:
            err("udp", "udp(address,port) است")
        out = make_constructor("udpport", 0,
                               setup_udpport)(it, [])
        st = legacy_from(out, "udp", {
            "RemoteHost": text("udp", a[0]),
            "RemotePort": num("udp", a[1])})
        return snapshot(st)

    def b_icdevice(it, a):
        if len(a) != 2:
            err("icdevice", "icdevice(driver,interface) است")
        driver = text("icdevice", a[0])
        if is_instr(a[1]):
            iface = st_of("icdevice", a[1])
            props = {"Driver": driver,
                     "Interface": iface["cls"],
                     "ResourceName": iface["props"].get(
                         "ResourceName", "")}
        else:
            props = {"Driver": driver, "Interface": "",
                     "ResourceName": text("icdevice", a[1])}
        st = new_state("icdevice", props)
        st["status"] = "closed"
        return snapshot(st)

    def b_connect(it, a):
        if not a or not is_instr(a[0]):
            err("connect", "connect(obj) است")
        st = st_of("connect", a[0])
        if st["cls"] not in LEGACY:
            err("connect", "connect برای icdevice و شیء "
                           "قدیمی است (D6)")
        st["status"] = "open"
        return snapshot(st)

    def b_disconnect(it, a):
        if not a or not is_instr(a[0]):
            err("disconnect", "disconnect(obj) است")
        st = st_of("disconnect", a[0])
        if st["cls"] not in LEGACY:
            err("disconnect", "disconnect برای icdevice و "
                              "شیء قدیمی است (D6)")
        st["status"] = "closed"
        return snapshot(st)

    def b_invoke(it, a):
        if not a or not is_instr(a[0]):
            err("invoke", "invoke(icdevice[,method]) است")
        st = st_of("invoke", a[0])
        if st["cls"] != "icdevice":
            err("invoke", "invoke برای icdevice است (D6)")
        if len(a) == 1:
            # no real driver: the honest method list is empty
            return CellArray([[]])
        err("invoke", "روش درایور واقعی در دست نیست؛ روش "
                      "ساختگی ساخته نمی‌شود (D6)")

    def b_propinfo(it, a):
        if not a or not is_instr(a[0]):
            err("propinfo", "propinfo(obj[,property]) است")
        st = st_of("propinfo", a[0])
        snap = snapshot(st)
        names = [f for f in snap.fields
                 if f not in ("InstrId", "InstrClass")]
        if len(a) > 1:
            prop = text("propinfo", a[1]).strip()
            if prop not in names:
                err("propinfo", f"ویژگی ناشناخته {prop}")
            names = [prop]
        f = {"PropertyNames": CellArray([[n] for n in names]),
             "Access": CellArray(
                 [["read-only" if n in READ_ONLY
                   else "read-write"] for n in names])}
        return StructArray(list(f), [[f]])

    def b_instrreset(it, a):
        count = len(REG)
        for st in list(REG.values()):
            close_net(st)
        REG.clear()
        TOMB.clear()
        CB.clear()
        MEM.clear()
        ASYNC.clear()
        return one(count)

    def b_instrfindall(it, a):
        return find_struct(None, include_tomb=True)

    def b_instrcallback(it, a):
        if a and is_instr(a[0]):
            st = st_of("instrcallback", a[0])
            cb = cb_of(st)
            f = {"InstrClass": st["cls"],
                 "BytesAvailableFcnMode": st["cb_mode"],
                 "BytesAvailableFcnCount": one(st["cb_count"]),
                 "CallbackCount": one(cb["count"]),
                 "LastCallbackError": cb["error"]}
            return StructArray(list(f), [[f]])
        return find_struct(None)

    def b_obj2mfile(it, a):
        if len(a) != 2 or not is_instr(a[0]):
            err("obj2mfile", "obj2mfile(obj,filename) است")
        st = st_of("obj2mfile", a[0])
        fname = text("obj2mfile", a[1])
        if not fname.endswith(".m"):
            fname += ".m"
        p = st["props"]
        cls = st["cls"]
        if cls in ("visadev", "visa"):
            ctor = f"visadev('{p.get('ResourceName', '')}')"
        elif cls in ("serialport", "serial"):
            ctor = (f"serialport('{p.get('Port', '')}',"
                    f"{p.get('BaudRate', 9600):g})")
        elif cls in ("tcpclient", "tcpip"):
            ctor = (f"tcpclient('{p.get('Address', '')}',"
                    f"{p.get('Port', 0):g})")
        elif cls == "tcpserver":
            ctor = (f"tcpserver('{p.get('Address', '')}',"
                    f"{p.get('Port', 0):g})")
        elif cls in ("udpport", "udp"):
            ctor = "udpport()"
        elif cls == "icdevice":
            ctor = (f"icdevice('{p.get('Driver', '')}',"
                    f"'{p.get('ResourceName', '')}')")
        else:
            ctor = f"% {cls}: recreation not modelled (D6)"
        with open(fname, "w", encoding="utf-8") as fh:
            fh.write("% obj2mfile recreation (step 689)\n"
                     f"obj = {ctor};\n")
        return one(1)

    def b_readasync(it, a):
        if not a or not is_instr(a[0]):
            err("readasync", "readasync(obj) است")
        st = st_of("readasync", a[0])
        ASYNC.add(st["id"])
        poll(it, st)
        maybe_fire(it, st)
        return snapshot(st)

    def b_stopasync(it, a):
        if not a or not is_instr(a[0]):
            err("stopasync", "stopasync(obj) است")
        st = st_of("stopasync", a[0])
        ASYNC.discard(st["id"])
        return snapshot(st)

    # ---------- registration ----------
    def override(name, fn, example, arity=None):
        help_text = ORIG_HELP.get(name, name)
        head = help_text.split("مثال:", 1)[0].rstrip()
        help_text = head + "\nمثال: " + example
        S[name] = (fn, help_text,
                   ORIG_ARITY.get(name, (-1, 1))
                   if arity is None else arity,
                   ORIG_CAT.get(name, CAT))

    def new(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    # constructors (9)
    override("visadev", make_constructor("visadev", 1),
             "v=visadev('COM689'); s=strcmp(v.Interface,'ASRL')")
    override("tcpclient",
             make_constructor("tcpclient", 2, setup_tcpclient),
             "t=tcpclient('127.0.0.1',4689); s=t.Port")
    override("tcpserver",
             make_constructor("tcpserver", 2, setup_tcpserver),
             "t=tcpserver('127.0.0.1',4689); s=t.Port; "
             "delete(t);")
    override("udpport",
             make_constructor("udpport", 0, setup_udpport),
             "u=udpport('LocalPort',9689); s=u.LocalPort; "
             "delete(u);")
    override("serialport",
             make_constructor("serialport", 2,
                              setup_serialport),
             "p=serialport('COM689',9600); s=p.BaudRate")
    override("spi", make_constructor("spi", 3),
             "d=spi('aardvark',0,0); "
             "s=strcmp(d.Vendor,'aardvark')")
    override("i2c", make_constructor("i2c", 3),
             "d=i2c('Aardvark',0,'50h'); s=d.RemoteAddress")
    override("aardvark", make_constructor("aardvark", 1),
             "a=aardvark(); s=strcmp(a.InstrClass,'aardvark')")
    override("ni845x", make_constructor("ni845x", 1),
             "a=ni845x(); s=strcmp(a.InstrClass,'ni845x')")
    override("device", make_constructor("device", 2),
             "a=aardvark(); d=device(a,80); s=d.RemoteAddress")
    # io (16)
    override("writeline", b_writeline,
             "v=visadev('COM689'); s=writeline(v,'*RST')")
    override("readline", b_readline,
             "v=visadev('COM689'); writeline(v,'HELLO'); "
             "s=strcmp(readline(v),'HELLO')")
    override("write", b_write,
             "t=tcpclient('127.0.0.1',4690); s=write(t,[1 2 3])")
    override("writebinblock", b_writebinblock,
             "v=visadev('COM689'); s=writebinblock(v,[1 2 3])")
    override("readbinblock", b_readbinblock,
             "v=visadev('COM689'); writebinblock(v,[4 5]); "
             "d=readbinblock(v); s=d(2)")
    override("writeread", b_writeread,
             "v=visadev('COM689'); "
             "s=numel(writeread(v,'*IDN?'))>0")
    override("configureTerminator", b_configure_terminator,
             "v=visadev('COM689'); "
             "w=configureTerminator(v,'CR/LF'); "
             "s=strcmp(w.Terminator,'CR/LF')")
    override("configureCallback", b_configure_callback,
             "p=serialport('COM689',9600); "
             "configureCallback(p,'byte',2,'cb689'); "
             "writeline(p,'abcd'); "
             "s=getpinstatus(p).CallbackCount")
    override("flush", b_flush,
             "v=visadev('COM689'); writeline(v,'X'); s=flush(v)")
    override("visastatus", b_visastatus,
             "v=visadev('COM689'); "
             "s=strcmp(visastatus(v),'open')")
    override("visatrigger", b_visatrigger,
             "v=visadev('GPIB0::3::INSTR'); s=visatrigger(v)")
    override("getpinstatus", b_getpinstatus,
             "p=serialport('COM689',9600); setRTS(p,1); "
             "s=getpinstatus(p).ClearToSend")
    override("setDTR", make_set_pin("setDTR", "dtr"),
             "p=serialport('COM689',9600); s=setDTR(p,1)")
    override("setRTS", make_set_pin("setRTS", "rts"),
             "p=serialport('COM689',9600); s=setRTS(p,1)")
    override("serialbreak", b_serialbreak,
             "p=serialport('COM689',9600); s=serialbreak(p)")
    override("writeAndRead", b_write_and_read,
             "d=spi('aardvark',0,0); "
             "r=writeAndRead(d,[3 0 0 0]); s=r(1)")
    # discovery (8)
    override("visadevlist", b_visadevlist,
             "v=visadev('COM689'); s=height(visadevlist())>=1")
    override("visadevfind",
             lambda it, a: find_struct(("visadev",)),
             "v=visadev('COM689'); s=numel(visadevfind())>=1")
    override("tcpclientfind",
             lambda it, a: find_struct(("tcpclient",)),
             "t=tcpclient('127.0.0.1',4691); "
             "s=numel(tcpclientfind())>=1")
    override("udpportfind",
             lambda it, a: find_struct(("udpport",)),
             "u=udpport(); s=numel(udpportfind())>=1; "
             "delete(u);")
    override("serialportlist", b_serialportlist,
             "p=serialport('COM689',9600); "
             "s=numel(serialportlist())>=1")
    override("serialportfind",
             lambda it, a: find_struct(("serialport",)),
             "p=serialport('COM689',9600); "
             "s=numel(serialportfind())>=1")
    override("instrhwinfo", b_instrhwinfo,
             "info=instrhwinfo(); s=info.NumObjects>=0")
    override("instrfind", lambda it, a: find_struct(None),
             "v=visadev('COM689'); s=numel(instrfind())>=1")
    # generic protocol (17)
    override("read", b_read,
             "v=visadev('COM689'); write(v,[7 8 9]); "
             "s=read(v,3)")
    override("delete", b_delete,
             "v=visadev('COM689'); delete(v); "
             "s=isvalid(v)==0")
    override("fopen", b_fopen,
             "v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
             "s=strcmp(get(v,'Status'),'open'); fclose(v);")
    override("fclose", b_fclose,
             "v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
             "fclose(v); s=strcmp(get(v,'Status'),'closed')")
    override("fprintf", b_fprintf,
             "v=serial('COM689'); fopen(v); "
             "fprintf(v,'%s','HELLO'); "
             "s=strcmp(readline(v),'HELLO')")
    override("fscanf", b_fscanf,
             "v=serial('COM689'); fopen(v); "
             "fprintf(v,'%d',42); s=fscanf(v,'%d')")
    override("fread", b_fread,
             "v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
             "fwrite(v,[7 8]); s=fread(v,2,'uint8')'")
    override("fwrite", b_fwrite,
             "v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
             "s=fwrite(v,[7 8])")
    override("get", b_get,
             "v=visadev('COM689'); writeline(v,'abc'); "
             "s=get(v,'NumBytesAvailable')")
    override("set", b_set,
             "v=set(visadev('COM689'),'Terminator','CR'); "
             "s=strcmp(v.Terminator,'CR')")
    override("class", b_class,
             "s=strcmp(class(visadev('COM689')),'visadev')")
    override("isa", b_isa,
             "s=isa(visadev('COM689'),'visadev')")
    override("isvalid", b_isvalid,
             "v=visadev('COM689'); delete(v); "
             "s=isvalid(v)==0")
    override("properties", b_properties,
             "s=numel(properties(visadev('COM689')))>0")
    override("methods", b_methods,
             "s=numel(methods(visadev('COM689')))>0")
    override("fieldnames", b_fieldnames,
             "s=numel(fieldnames(visadev('COM689')))>0")
    override("isobject", b_isobject,
             "s=isobject(visadev('COM689'))")
    # new names (15)
    new("icdevice", b_icdevice,
        "d = icdevice(driver,interface)\nشیء دستگاه IVI "
        "می‌سازد.\nمثال: d=icdevice('x.mdd','COM689'); "
        "s=strcmp(d.Driver,'x.mdd')", (2, 1))
    new("connect", b_connect,
        "connect(d)\nبه icdevice وصل می‌شود.\n"
        "مثال: d=icdevice('x.mdd','COM689'); connect(d); "
        "s=strcmp(get(d,'Status'),'open')", (1, 1))
    new("disconnect", b_disconnect,
        "disconnect(d)\nاتصال icdevice را می‌برد.\n"
        "مثال: d=icdevice('x.mdd','COM689'); connect(d); "
        "disconnect(d); s=strcmp(get(d,'Status'),'closed')",
        (1, 1))
    new("invoke", b_invoke,
        "methods = invoke(d)\nروش‌های درایور icdevice است.\n"
        "مثال: d=icdevice('x.mdd','COM689'); "
        "s=numel(invoke(d))==0", (-1, 1))
    new("propinfo", b_propinfo,
        "info = propinfo(obj)\nاطلاعات ویژگی‌های شیء است.\n"
        "مثال: s=numel(propinfo(visadev('COM689'))"
        ".PropertyNames)>0", (-1, 1))
    new("instrreset", b_instrreset,
        "instrreset\nهمهٔ شیءهای ابزار را می‌بندد و پاک "
        "می‌کند.\nمثال: v=visadev('COM689'); instrreset(); "
        "s=isvalid(v)==0", (0, 1))
    new("instrfindall", b_instrfindall,
        "objs = instrfindall\nهمهٔ شیءها با حذف‌شده‌ها را "
        "می‌یابد.\nمثال: v=visadev('COM689'); "
        "s=numel(instrfindall())>=1", (0, 1))
    new("instrcallback", b_instrcallback,
        "info = instrcallback(obj)\nاطلاعات callback شیء "
        "است.\nمثال: p=serialport('COM689',9600); "
        "s=instrcallback(p).CallbackCount", (-1, 1))
    new("obj2mfile", b_obj2mfile,
        "obj2mfile(obj,filename)\nفایل بازساخت شیء می‌نویسد.\n"
        "مثال: v=visadev('COM689'); "
        "s=obj2mfile(v,[tempdir '/obj689.m'])", (2, 1))
    new("visa", b_visa,
        "v = visa(vendor,resourceName)\nشیء قدیمی VISA "
        "می‌سازد.\nمثال: v=visa('ni','GPIB0::2::INSTR'); "
        "s=strcmp(class(v),'visa')", (2, 1))
    new("gpib", b_gpib,
        "g = gpib(vendor,boardIndex,address)\nشیء قدیمی GPIB "
        "می‌سازد.\nمثال: g=gpib('ni',0,2); s=g.PrimaryAddress",
        (3, 1))
    new("serial", b_serial,
        "s = serial(port)\nشیء قدیمی سریال می‌سازد.\n"
        "مثال: p=serial('COM689'); s=p.BaudRate", (-1, 1))
    new("tcpip", b_tcpip,
        "t = tcpip(address,port)\nشیء قدیمی TCP/IP می‌سازد.\n"
        "مثال: t=tcpip('127.0.0.1',4692); s=t.Port", (-1, 1))
    new("udp", b_udp,
        "u = udp(address,port)\nشیء قدیمی UDP می‌سازد.\n"
        "مثال: u=udp('127.0.0.1',4693); s=u.RemotePort; "
        "delete(u);", (-1, 1))
    new("readasync", b_readasync,
        "readasync(obj)\nخواندن ناهمگام قدیمی را آغاز می‌کند.\n"
        "مثال: v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
        "readasync(v); s=strcmp(get(v,'Status'),'open')",
        (-1, 1))
    new("stopasync", b_stopasync,
        "stopasync(obj)\nخواندن ناهمگام را می‌ایستاند.\n"
        "مثال: v=visa('ni','GPIB0::2::INSTR'); fopen(v); "
        "readasync(v); stopasync(v); "
        "s=strcmp(get(v,'Status'),'open')", (1, 1))
    return S
