"""گام ۶۷۸ — هستهٔ HDL Coder: پارامتر و بررسی و تولید RTL
(لاین ۲).

نامزدها سنجیده شدند: Sensor Fusion و Navigation و Robotics و
UAV و Antenna و RF و Medical Imaging در گام‌های پیشین
پوشیده‌اند؛ Simscape و AUTOSAR و SoC و DDS و IEC تقریباً همه
نقطه‌دارند (simscape.Value و autosar.api و مانند آن) و
فراخوانی نقطه‌دار در این موتور به BUILTINS نمی‌رسد؛ HDL
Coder در گام ۶۷۴ با پانزده نام سادهٔ مستند کنار گذاشته شد و
اکنون با جست‌وجوی فهرست رسمی نوزده نام سادهٔ مستند غایب
دارد و برداشته شد. در آغاز لاین شمار builtinها ۵۳۲۱ بود و
غیبت هر ۱۹ نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد؛ افزودهٔ این فایل دقیقاً ۱۹ است: makehdl و
makehdltb و checkhdl و importhdl و hdlsetup و
hdlsetuptoolpath و hdlsetuphlstoolpath و hdlset_param و
hdlget_param و hdlsaveparams و hdlrestoreparams و
hdldispmdlparams و hdldispblkparams و hdlcleanup و
genhdltdb و hdladvisor و hdlcodeadvisor و hdllib و hdlcoder.
قراردادها از صفحات رسمی MathWorks خوانده شد
(https://www.mathworks.com/help/hdlcoder/programmatic-workflow.html
و صفحهٔ هر نام): makehdl(dut[,Name,Value]) کد RTL و
makehdltb تست‌بنچ می‌سازد و TargetLanguage از VHDL و
Verilog است و TargetDirectory پیش‌فرض hdlsrc و
HDLSubsystem زیرسیستم DUT است؛ checkhdl گزارش سازگاری
system_report.html می‌سازد و با خروجی، ساختار 1xN با
فیلدهای path و type و message و level برمی‌گرداند و سه سطح
Error و Warning و Message دارد؛ hdlsetup(model) پارامترهای
مدل را برای تولید HDL می‌نشاند (Solver برابر
FixedStepDiscrete و FixedStep برابر auto و AlgebraicLoopMsg
برابر error و DefaultParameterBehavior برابر Inlined)؛
hdlset_param(path,Name,Value) و hdlget_param(path,Name) و
hdlget_param(path,'all') سلول نام/مقدار است و
hdlsaveparams(dut[,file]) پارامترهای غیرپیش‌فرض را به صورت
فراخوانی hdlset_param می‌نویسد و hdlrestoreparams آن را
برمی‌گرداند و hdldispmdlparams و hdldispblkparams
غیرپیش‌فرض‌ها را نشان می‌دهند و با 'all' همه را؛
hdlsetuptoolpath('ToolName',T,'ToolPath',P) مسیر ابزار
سنتز را برمی‌گرداند؛ importhdl(file) مدل سیمولینک از
Verilog/VHDL می‌سازد؛ genhdltdb(Name=Value) پایگاه زمان‌بندی
دستگاه هدف را به MAT صادر می‌کند. مدل‌ها همان رجیستری
new_system/add_block گام‌های ۶۶۵ و ۶۷۳‌اند (دسترسی از
closure، D8). انحراف‌ها D1 تا D8 در fuzz678-fa.md. ثبت با
glob خودکار ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی
override نمی‌شود.
"""
import os
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "HDL Coder"

    # per-model HDL state: name -> {"model": {}, "blocks": {}}
    STATE = {}
    TOOLS = {}            # tool name -> path (hdlsetuptoolpath)
    HLS_TOOLS = {}
    GENERATED = []        # files written by makehdl/makehdltb
    ADVISORS = []         # advisor sessions opened (no GUI, D2)

    MODEL_DEFAULTS = {
        "TargetLanguage": "VHDL",
        "TargetDirectory": "hdlsrc",
        "HDLSubsystem": "",
        "BlockGenerateLabel": "_gen",
        "OutputGenerateLabel": "outputgen",
        "OutputType": "Same as input data type",
        "MinimizeClockEnables": "off",
        "GeneratedModel": "on",
        "ResourceReport": "off",
        "OptimizationReport": "off",
        "ShareAdders": "off",
        "ShareMultipliers": "off",
        "AdderSharingMinimumBitwidth": 0,
        "MultiplierSharingMinimumBitwidth": 0,
        "SynthesisTool": "",
        "TargetPlatform": "",
        "CriticalPathEstimation": "off",
        "DefaultParameterBehavior": "Tunable",
    }
    BLOCK_DEFAULTS = {
        "Architecture": "default",
        "SharingFactor": 0,
        "OutputPipeline": 0,
        "InputPipeline": 0,
        "UseRAM": "auto",
        "ConstrainedOutputPipeline": 0,
        "DistributedPipelining": "off",
        "StreamingFactor": 0,
    }
    ONOFF = {"MinimizeClockEnables", "GeneratedModel",
             "ResourceReport", "OptimizationReport",
             "ShareAdders", "ShareMultipliers",
             "CriticalPathEstimation", "DistributedPipelining"}
    # block types this engine can build, split by HDL support
    HDL_OK = {"Gain", "Constant", "Sum", "Product", "Math",
              "Inport", "Outport", "SubSystem", "Terminator",
              "Ground"}
    HDL_WARN = {"Scope", "Sin"}
    HDL_ERR = {"Integrator", "TransferFcn", "EntityGenerator",
               "Queue", "EntityServer", "EntityTerminator",
               "ResourcePool", "ResourceAcquirer",
               "ResourceReleaser", "MATLABDiscreteEventSystem"}
    TOOL_NAMES = {"Xilinx Vivado", "Xilinx ISE",
                  "Altera Quartus II", "Intel Quartus Pro",
                  "Microchip Libero SoC", "Xilinx Vitis HLS",
                  "Cadence Stratus", "Mentor Graphics Precision",
                  "Synopsys Synplify Pro"}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def text_arg(name, v, what):
        t = text_of(v)
        if t is None or not t.strip():
            err(name, f"{what} رشتهٔ ناتهی است")
        return t.strip()

    def texts_of(v):
        t = text_of(v)
        if t is not None:
            return [t.strip()]
        if isinstance(v, (CellArray, StringArray)):
            out = []
            for row in v.data:
                for x in row:
                    tx = text_of(x)
                    if tx is None:
                        return None
                    out.append(tx.strip())
            return out
        return None

    def num_scalar(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} عددی است")
        a = np.asarray(as_array(v), dtype=float).ravel()
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a[0])

    # ---------- shared model registry (steps 665/673, D8) ----
    def _closure(fn_name):
        try:
            import mr as _mr
            fn = _mr.BUILTINS.get(fn_name)
            if fn is None or not fn.__closure__:
                return {}
            return dict(zip(fn.__code__.co_freevars,
                            [c.cell_contents
                             for c in fn.__closure__]))
        except Exception:
            return {}

    def models():
        m = _closure("new_system").get("MODELS")
        return m if isinstance(m, dict) else {}

    def handles():
        h = _closure("close_system").get("HANDLES")
        return h if isinstance(h, dict) else {}

    def resolve(name, v):
        """-> (model, block|None, path)"""
        ms = models()
        t = text_of(v)
        if t is not None:
            t = t.strip()
            if t in ms:
                return ms[t], None, t
            if "/" in t:
                mname, bname = t.split("/", 1)
                model = ms.get(mname)
                if model is not None and \
                        bname in model["blocks"]:
                    return model, model["blocks"][bname], t
            err(name, f"مدل یا بلاک {t} بارگذاری نشده است؛ "
                      "نخست new_system")
        x = num_scalar(name, v, "هدف")
        if x in handles():
            _k, model, block = handles()[x]
            path = model["name"] + ("/" + block["name"]
                                    if block else "")
            return model, block, path
        err(name, "هدف نام مدل، مسیر بلاک یا handle است")

    def state_of(model):
        return STATE.setdefault(model["name"],
                                {"model": {}, "blocks": {}})

    def pairs(name, args):
        if len(args) % 2:
            err(name, "Name,Value جفت است")
        out = []
        for i in range(0, len(args), 2):
            out.append((text_arg(name, args[i], "Name"),
                        args[i + 1]))
        return out

    def check_value(name, param, value, defaults):
        if param not in defaults:
            err(name, f"پارامتر HDL ناشناخته {param} (D3)")
        dflt = defaults[param]
        if isinstance(dflt, (int, float)):
            x = num_scalar(name, value, param)
            if x != int(x) or x < 0:
                err(name, f"{param} عدد صحیح نامنفی است")
            return int(x)
        t = text_of(value)
        if t is None:
            err(name, f"{param} رشته است")
        t = t.strip()
        if param in ONOFF:
            if t.lower() not in ("on", "off"):
                err(name, f"{param} از on و off است")
            return t.lower()
        if param == "TargetLanguage":
            canon = {"vhdl": "VHDL", "verilog": "Verilog",
                     "systemverilog": "SystemVerilog"}
            if t.lower() not in canon:
                err(name, "TargetLanguage از VHDL و Verilog "
                          "و SystemVerilog است")
            return canon[t.lower()]
        if param == "UseRAM":
            if t.lower() not in ("auto", "on", "off"):
                err(name, "UseRAM از auto و on و off است")
            return t.lower()
        return t

    def get_params(model, block, path):
        st = state_of(model)
        if block is None:
            merged = dict(MODEL_DEFAULTS)
            merged.update(st["model"])
            return merged, MODEL_DEFAULTS
        merged = dict(BLOCK_DEFAULTS)
        merged.update(st["blocks"].get(path, {}))
        return merged, BLOCK_DEFAULTS

    def set_params(name, model, block, path, nv):
        st = state_of(model)
        defaults = MODEL_DEFAULTS if block is None \
            else BLOCK_DEFAULTS
        # validate all before applying any
        checked = [(p, check_value(name, p, v, defaults))
                   for p, v in nv]
        store = st["model"] if block is None else \
            st["blocks"].setdefault(path, {})
        for p, v in checked:
            if v == defaults[p]:
                store.pop(p, None)
            else:
                store[p] = v
        return checked

    def cell_pairs(d):
        rows = []
        for k in sorted(d):
            v = d[k]
            rows.append([k, one(v) if isinstance(
                v, (int, float)) else str(v)])
        return CellArray(rows if rows else [[]])

    # ---------- hdlset_param / hdlget_param ----------
    def b_hdlset_param(it, a):
        name = "hdlset_param"
        if len(a) < 3:
            err(name, "hdlset_param(path,Name,Value,...)")
        model, block, path = resolve(name, a[0])
        checked = set_params(name, model, block, path,
                             pairs(name, a[1:]))
        return one(len(checked))

    def b_hdlget_param(it, a):
        name = "hdlget_param"
        if len(a) != 2:
            err(name, "value = hdlget_param(path,Name)")
        model, block, path = resolve(name, a[0])
        param = text_arg(name, a[1], "Name")
        merged, defaults = get_params(model, block, path)
        if param == "all":
            return cell_pairs(merged)
        if param not in defaults:
            err(name, f"پارامتر HDL ناشناخته {param} (D3)")
        v = merged[param]
        return one(v) if isinstance(v, (int, float)) else v

    def disp(name, a, want_block):
        if not 1 <= len(a) <= 2:
            err(name, f"{name}(path[,'all'])")
        model, block, path = resolve(name, a[0])
        if want_block and block is None:
            err(name, "هدف بلاک است نه مدل")
        if not want_block and block is not None:
            err(name, "هدف مدل است نه بلاک")
        mode = text_arg(name, a[1], "mode") \
            if len(a) == 2 else ""
        if mode not in ("", "all"):
            err(name, "mode فقط 'all' است")
        merged, defaults = get_params(model, block, path)
        if mode == "all":
            return cell_pairs(merged)
        nondef = {k: v for k, v in merged.items()
                  if v != defaults[k]}
        return cell_pairs(nondef)

    # ---------- save / restore params ----------
    def save_lines(model, dut_path):
        st = state_of(model)
        lines = []
        for p in sorted(st["model"]):
            v = st["model"][p]
            lines.append(
                f"hdlset_param('{model['name']}','{p}',"
                f"{v!r});" if isinstance(v, str) else
                f"hdlset_param('{model['name']}','{p}',{v});")
        for bpath in sorted(st["blocks"]):
            for p in sorted(st["blocks"][bpath]):
                v = st["blocks"][bpath][p]
                lines.append(
                    f"hdlset_param('{bpath}','{p}',{v!r});"
                    if isinstance(v, str) else
                    f"hdlset_param('{bpath}','{p}',{v});")
        return lines

    def b_hdlsaveparams(it, a):
        name = "hdlsaveparams"
        if not 1 <= len(a) <= 3:
            err(name, "hdlsaveparams(dut[,filename[,force]])")
        model, _b, path = resolve(name, a[0])
        lines = save_lines(model, path)
        if len(a) >= 2:
            fname = text_arg(name, a[1], "filename")
            force = len(a) == 3 and \
                num_scalar(name, a[2], "force") != 0
            if os.path.exists(fname) and not force:
                err(name, f"فایل {fname} هست؛ force=1 برای "
                          "بازنویسی (D5)")
            with open(fname, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + ("\n" if lines
                                             else ""))
            return fname
        return CellArray([[l] for l in lines] if lines
                         else [[]])

    _LINE = re.compile(
        r"hdlset_param\('([^']*)','([^']*)',"
        r"('[^']*'|-?\d+(?:\.\d+)?)\);")

    def b_hdlrestoreparams(it, a):
        name = "hdlrestoreparams"
        if len(a) != 2:
            err(name, "hdlrestoreparams(dut,filename)")
        model, _b, _p = resolve(name, a[0])
        fname = text_arg(name, a[1], "filename")
        if not os.path.exists(fname):
            err(name, f"فایل {fname} نیست")
        with open(fname, encoding="utf-8") as fh:
            text = fh.read()
        # restore replaces current nondefault settings (D5)
        STATE[model["name"]] = {"model": {}, "blocks": {}}
        n = 0
        for m in _LINE.finditer(text):
            path, param, raw = m.groups()
            value = raw[1:-1] if raw.startswith("'") \
                else float(raw)
            _m, block, rpath = resolve(name, path)
            if _m["name"] != model["name"]:
                err(name, "فایل پارامتر مدل دیگری است")
            set_params(name, model, block, rpath,
                       [(param, value if isinstance(value, str)
                         else one(value))])
            n += 1
        return one(n)

    # ---------- hdlsetup ----------
    SETUP = {"Solver": "FixedStepDiscrete", "FixedStep": "auto",
             "AlgebraicLoopMsg": "error"}

    def b_hdlsetup(it, a):
        name = "hdlsetup"
        if len(a) != 1:
            err(name, "hdlsetup(modelname)")
        model, block, _p = resolve(name, a[0])
        if block is not None:
            err(name, "hdlsetup مدل می‌گیرد نه بلاک")
        model.setdefault("params", {}).update(SETUP)
        st = state_of(model)
        st["model"]["DefaultParameterBehavior"] = "Inlined"
        return struct({"Model": model["name"],
                       "Solver": SETUP["Solver"],
                       "FixedStep": SETUP["FixedStep"],
                       "AlgebraicLoopMsg":
                           SETUP["AlgebraicLoopMsg"],
                       "DefaultParameterBehavior": "Inlined",
                       "HDLClass": "hdlsetup"})

    # ---------- tool paths ----------
    def toolpath(name, store):
        def fn(it, a):
            nv = dict(pairs(name, a))
            if set(nv) != {"ToolName", "ToolPath"}:
                err(name, f"{name}('ToolName',T,'ToolPath',P)")
            tool = text_arg(name, nv["ToolName"], "ToolName")
            path = text_arg(name, nv["ToolPath"], "ToolPath")
            if tool not in TOOL_NAMES:
                err(name, f"ابزار ناشناخته {tool} (D6)")
            store[tool] = path
            return path
        return fn

    # ---------- compatibility check ----------
    def check_entries(model, block, path):
        entries = []
        blocks = [(bname, model["blocks"][bname])
                  for bname in model["order"]] \
            if block is None else \
            [(block["name"], block)]
        for bname, b in blocks:
            bpath = model["name"] + "/" + bname
            typ = b.get("type", "")
            if typ in HDL_ERR:
                entries.append({
                    "path": bpath, "type": "block",
                    "message": f"Block type {typ} is not "
                               "supported for HDL code "
                               "generation.",
                    "level": "Error"})
            elif typ in HDL_WARN:
                entries.append({
                    "path": bpath, "type": "block",
                    "message": f"Block type {typ} is ignored "
                               "or approximated in HDL code "
                               "generation.",
                    "level": "Warning"})
            elif typ not in HDL_OK:
                entries.append({
                    "path": bpath, "type": "block",
                    "message": f"Block type {typ} has no HDL "
                               "support entry in this engine.",
                    "level": "Message"})
        if not blocks:
            entries.append({
                "path": path, "type": "model",
                "message": "Model has no blocks.",
                "level": "Message"})
        return entries

    def apply_nv(name, model, a):
        """Name-value options of makehdl/checkhdl: model-level
        HDL params, applied for this call and kept (documented
        makehdl options persist as model settings)."""
        if a:
            set_params(name, model, None, model["name"],
                       pairs(name, a))
        merged, _d = get_params(model, None, model["name"])
        return merged

    def dut_of(name, a):
        if not a:
            err(name, f"{name}(dut[,Name,Value,...])")
        model, block, path = resolve(name, a[0])
        opts = apply_nv(name, model, a[1:])
        sub = opts.get("HDLSubsystem") or ""
        if sub and block is None:
            model, block, path = resolve(name, sub)
        return model, block, path, opts

    def b_checkhdl(it, a):
        name = "checkhdl"
        if not a:
            # documented bare checkhdl: current model
            ms = models()
            if not ms:
                err(name, "مدل جاری نیست؛ checkhdl(dut)")
            a = [next(reversed(ms))]
        model, block, path, opts = dut_of(name, a)
        entries = check_entries(model, block, path)
        target = opts["TargetDirectory"]
        os.makedirs(target, exist_ok=True)
        report = os.path.join(
            target, path.replace("/", "_") + "_report.html")
        rows = "".join(
            f"<tr><td>{e['level']}</td><td>{e['path']}</td>"
            f"<td>{e['message']}</td></tr>" for e in entries)
        with open(report, "w", encoding="utf-8") as fh:
            fh.write("<html><head><title>HDL Code "
                     "Generation Check Report</title></head>"
                     f"<body><h1>{path}</h1><table>{rows}"
                     "</table></body></html>\n")
        if not entries:
            return StructArray(
                ["path", "type", "message", "level"], [[]])
        return StructArray(["path", "type", "message",
                            "level"], [[dict(e)
                                        for e in entries]])

    # ---------- RTL generation (skeleton, D1) ----------
    def ident(s):
        return re.sub(r"\W", "_", s)

    def rtl_text(model, block, path, opts, testbench=False):
        lang = opts["TargetLanguage"]
        dut = ident(path.rsplit("/", 1)[-1])
        if testbench:
            dut += "_tb"
        blocks = [(bname, model["blocks"][bname])
                  for bname in model["order"]] \
            if block is None else [(block["name"], block)]
        lines = []
        if lang == "VHDL":
            lines += [f"-- Generated by Taraz HDL Coder "
                      f"core from {path} (D1 skeleton)",
                      "library IEEE;",
                      "use IEEE.STD_LOGIC_1164.ALL;",
                      f"entity {dut} is",
                      "end entity;",
                      f"architecture rtl of {dut} is"]
            for bname, b in blocks:
                lines.append(f"  signal {ident(bname)}_out "
                             ": std_logic_vector(31 downto "
                             "0);")
            lines.append("begin")
            for bname, b in blocks:
                typ = b.get("type", "")
                p = b.get("params", {})
                if typ == "Constant":
                    lines.append(
                        f"  {ident(bname)}_out <= "
                        f"std_logic_vector(to_signed("
                        f"{p.get('Value', '0')}, 32)); "
                        f"-- {bname}")
                elif typ == "Gain":
                    lines.append(
                        f"  -- {bname}: Gain "
                        f"{p.get('Gain', '1')}")
                else:
                    lines.append(f"  -- {bname}: {typ}")
            lines += ["end architecture;", ""]
        else:
            lines += [f"// Generated by Taraz HDL Coder "
                      f"core from {path} (D1 skeleton)",
                      f"module {dut};"]
            for bname, b in blocks:
                lines.append(f"  wire [31:0] "
                             f"{ident(bname)}_out;")
            for bname, b in blocks:
                typ = b.get("type", "")
                p = b.get("params", {})
                if typ == "Constant":
                    lines.append(
                        f"  assign {ident(bname)}_out = "
                        f"32'd{p.get('Value', '0')}; "
                        f"// {bname}")
                elif typ == "Gain":
                    lines.append(
                        f"  // {bname}: Gain "
                        f"{p.get('Gain', '1')}")
                else:
                    lines.append(f"  // {bname}: {typ}")
            lines += ["endmodule", ""]
        return "\n".join(lines)

    EXT = {"VHDL": ".vhd", "Verilog": ".v",
           "SystemVerilog": ".sv"}

    def make(name, testbench):
        def fn(it, a):
            model, block, path, opts = dut_of(name, a)
            entries = check_entries(model, block, path)
            errors = [e for e in entries
                      if e["level"] == "Error"]
            if errors:
                err(name, "مدل سازگار نیست: " +
                    "; ".join(e["path"] for e in errors) +
                    "؛ نخست checkhdl")
            target = opts["TargetDirectory"]
            os.makedirs(target, exist_ok=True)
            dut = ident(path.rsplit("/", 1)[-1])
            fname = os.path.join(
                target, dut + ("_tb" if testbench else "") +
                EXT[opts["TargetLanguage"]])
            with open(fname, "w", encoding="utf-8") as fh:
                fh.write(rtl_text(model, block, path, opts,
                                  testbench))
            GENERATED.append(fname)
            return struct({
                "System": path,
                "TargetLanguage": opts["TargetLanguage"],
                "TargetDirectory": target,
                "File": fname,
                "Blocks": one(len(model["order"])
                              if block is None else 1),
                "HDLClass": name})
        return fn

    # ---------- importhdl ----------
    def b_importhdl(it, a):
        name = "importhdl"
        if not a:
            err(name, "importhdl(FileNames[,Name,Value])")
        files = texts_of(a[0])
        if files is None:
            err(name, "FileNames نام فایل یا سلول نام‌هاست")
        if len(a) > 1:
            pairs(name, a[1:])      # options accepted, D7
        created = []
        for fname in files:
            if not re.search(r"\.(v|sv|vhd|vhdl)$", fname,
                             re.I):
                err(name, f"پسوند {fname} HDL نیست")
            if not os.path.exists(fname):
                err(name, f"فایل {fname} نیست")
            with open(fname, encoding="utf-8",
                      errors="replace") as fh:
                src = fh.read()
            m = re.search(r"\bmodule\s+(\w+)\s*\(([^)]*)\)",
                          src) or re.search(
                r"\bentity\s+(\w+)\s+is\b(.*?)end\s+entity",
                src, re.S | re.I)
            if not m:
                err(name, f"در {fname} module/entity یافت نشد")
            mname = m.group(1)
            ms = models()
            if mname in ms:
                err(name, f"مدل {mname} از پیش هست")
            ins, outs = [], []
            if fname.lower().endswith((".v", ".sv")):
                for pm in re.finditer(
                        r"\b(input|output)\b\s*(?:reg\s*)?"
                        r"(?:\[[^\]]*\]\s*)?(\w+)", src):
                    (ins if pm.group(1) == "input"
                     else outs).append(pm.group(2))
                if not ins and not outs:
                    ports = [p.strip() for p in
                             m.group(2).split(",") if p.strip()]
                    ins = ports
            else:
                for pm in re.finditer(
                        r"(\w+)\s*:\s*(in|out)\b", m.group(2),
                        re.I):
                    (ins if pm.group(2).lower() == "in"
                     else outs).append(pm.group(1))
            model = {"name": mname, "blocks": {}, "order": [],
                     "lines": [],
                     "params": {"StopTime": "10",
                                "StartTime": "0"}}
            new_handle = _closure("new_system").get(
                "new_handle")
            if callable(new_handle):
                model["handle"] = new_handle("model", model)
            ms[mname] = model
            for i, p in enumerate(ins, 1):
                b = {"name": p, "type": "Inport",
                     "params": {"Port": str(i)},
                     "parent_path": ""}
                if callable(new_handle):
                    b["handle"] = new_handle("block", model, b)
                model["blocks"][p] = b
                model["order"].append(p)
            for i, p in enumerate(outs, 1):
                if p in model["blocks"]:
                    continue
                b = {"name": p, "type": "Outport",
                     "params": {"Port": str(i)},
                     "parent_path": ""}
                if callable(new_handle):
                    b["handle"] = new_handle("block", model, b)
                model["blocks"][p] = b
                model["order"].append(p)
            created.append(mname)
        return struct({"Model": created[0]
                       if len(created) == 1 else
                       CellArray([[c] for c in created]),
                       "Files": one(len(files)),
                       "HDLClass": "importhdl"})

    # ---------- genhdltdb / cleanup / advisors ----------
    def b_genhdltdb(it, a):
        name = "genhdltdb"
        nv = dict(pairs(name, a))
        allowed = {"SynthesisDeviceConfiguration",
                   "SynthesisDeviceFamily", "SynthesisDeviceName",
                   "SynthesisDevicePackage",
                   "SynthesisDeviceSpeedGrade",
                   "SynthesisDevicePart",
                   "TimingDatabaseDirectory",
                   "SynthesisToolName", "SynthesisToolPath",
                   "TimingGenerator"}
        unknown = set(nv) - allowed
        if unknown:
            err(name, "آرگومان ناشناخته " +
                ", ".join(sorted(unknown)) + " (D7)")
        if not ({"SynthesisDeviceConfiguration",
                 "SynthesisDevicePart",
                 "SynthesisDeviceFamily"} & set(nv)):
            err(name, "دستگاه هدف لازم است: "
                      "SynthesisDeviceConfiguration یا "
                      "SynthesisDevicePart")
        cfg = nv.get("SynthesisDeviceConfiguration")
        parts = texts_of(cfg) if cfg is not None else None
        family = parts[0] if parts else text_of(
            nv.get("SynthesisDeviceFamily")) or \
            text_of(nv.get("SynthesisDevicePart")) or ""
        target = text_of(nv.get("TimingDatabaseDirectory")) \
            or "timingdb"
        os.makedirs(target, exist_ok=True)
        fname = os.path.join(target, ident(family) +
                             "_timingdb.mat")
        with open(fname, "w", encoding="utf-8") as fh:
            fh.write("% Taraz timing database placeholder "
                     f"for {family} (D7)\n")
        return struct({"Family": family,
                       "Directory": target, "File": fname,
                       "HDLClass": "genhdltdb"})

    def b_hdlcleanup(it, a):
        if a:
            err("hdlcleanup", "hdlcleanup() آرگومان نمی‌گیرد")
        n = len(STATE) + len(TOOLS) + len(HLS_TOOLS)
        STATE.clear()
        TOOLS.clear()
        HLS_TOOLS.clear()
        GENERATED.clear()
        ADVISORS.clear()
        return one(n)

    def advisor(name, title):
        def fn(it, a):
            if len(a) > 1:
                err(name, f"{name}([model])")
            target = ""
            if a:
                _m, _b, target = resolve(name, a[0])
            ADVISORS.append((name, target))
            return struct({"Name": title, "System": target,
                           "IsOpen": one(1),
                           "HDLClass": name})
        return fn

    def b_hdllib(it, a):
        if a:
            err("hdllib", "hdllib() آرگومان نمی‌گیرد")
        return CellArray([[t] for t in sorted(HDL_OK)])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("makehdl", make("makehdl", False),
        "makehdl(dut[,Name,Value,...])\nکد RTL از مدل یا "
        "زیرسیستم می‌سازد.\n"
        "مثال: new_system('m678hdl'); "
        "add_block('built-in/Gain','m678hdl/G1'); "
        "r=makehdl('m678hdl','TargetDirectory',"
        "'/tmp/hdlsrc678'); s=strcmp(r.TargetLanguage,"
        "'VHDL')", (-1, 1))
    reg("makehdltb", make("makehdltb", True),
        "makehdltb(dut[,Name,Value,...])\nتست‌بنچ HDL "
        "می‌سازد.\n"
        "مثال: new_system('m678tb'); "
        "add_block('built-in/Gain','m678tb/G1'); "
        "r=makehdltb('m678tb','TargetDirectory',"
        "'/tmp/hdlsrc678'); s=exist(r.File,'file')>0",
        (-1, 1))
    reg("checkhdl", b_checkhdl,
        "output = checkhdl(dut)\nسازگاری مدل با تولید HDL "
        "را بررسی می‌کند.\n"
        "مثال: new_system('m678chk'); "
        "add_block('built-in/Integrator','m678chk/I1'); "
        "o=checkhdl('m678chk','TargetDirectory',"
        "'/tmp/hdlsrc678'); s=numel(o)", (-1, 1))
    reg("importhdl", b_importhdl,
        "importhdl(FileNames)\nاز Verilog/VHDL مدل سیمولینک "
        "می‌سازد.\n"
        "مثال: fid=fopen('/tmp/m678imp.v','w'); "
        "fprintf(fid,'module m678imp (a, y); input a; "
        "output y; assign y=a; endmodule'); fclose(fid); "
        "r=importhdl('/tmp/m678imp.v'); "
        "s=strcmp(r.Model,'m678imp')", (-1, 1))
    reg("hdlsetup", b_hdlsetup,
        "hdlsetup(modelname)\nپارامترهای مدل را برای تولید "
        "HDL می‌نشاند.\n"
        "مثال: new_system('m678setup'); r=hdlsetup"
        "('m678setup'); s=strcmp(r.Solver,"
        "'FixedStepDiscrete')", (1, 1))
    reg("hdlsetuptoolpath",
        toolpath("hdlsetuptoolpath", TOOLS),
        "p = hdlsetuptoolpath('ToolName',T,'ToolPath',P)\n"
        "مسیر ابزار سنتز را می‌نشاند.\n"
        "مثال: s=strcmp(hdlsetuptoolpath('ToolName',"
        "'Xilinx Vivado','ToolPath','/opt/vivado/bin'),"
        "'/opt/vivado/bin')", (-1, 1))
    reg("hdlsetuphlstoolpath",
        toolpath("hdlsetuphlstoolpath", HLS_TOOLS),
        "p = hdlsetuphlstoolpath('ToolName',T,'ToolPath',P)\n"
        "مسیر ابزار HLS را می‌نشاند.\n"
        "مثال: s=strcmp(hdlsetuphlstoolpath('ToolName',"
        "'Xilinx Vitis HLS','ToolPath','/opt/vitis/bin'),"
        "'/opt/vitis/bin')", (-1, 1))
    reg("hdlset_param", b_hdlset_param,
        "hdlset_param(path,Name,Value,...)\nپارامتر HDL مدل "
        "یا بلاک را می‌نشاند.\n"
        "مثال: new_system('m678set'); hdlset_param"
        "('m678set','TargetLanguage','Verilog'); "
        "s=strcmp(hdlget_param('m678set',"
        "'TargetLanguage'),'Verilog')", (-1, 1))
    reg("hdlget_param", b_hdlget_param,
        "value = hdlget_param(path,Name)\nمقدار پارامتر HDL "
        "را برمی‌گرداند؛ 'all' سلول همه است.\n"
        "مثال: new_system('m678get'); "
        "s=strcmp(hdlget_param('m678get',"
        "'TargetLanguage'),'VHDL')", (2, 1))
    reg("hdlsaveparams", b_hdlsaveparams,
        "hdlsaveparams(dut[,filename])\nپارامترهای "
        "غیرپیش‌فرض HDL را می‌نویسد.\n"
        "مثال: new_system('m678save'); hdlset_param"
        "('m678save','TargetLanguage','Verilog'); "
        "c=hdlsaveparams('m678save'); s=numel(c)", (-1, 1))
    reg("hdlrestoreparams", b_hdlrestoreparams,
        "hdlrestoreparams(dut,filename)\nپارامترهای HDL "
        "ذخیره‌شده را برمی‌گرداند.\n"
        "مثال: new_system('m678rest'); hdlset_param"
        "('m678rest','TargetLanguage','Verilog'); "
        "hdlsaveparams('m678rest','/tmp/m678rest.m',1); "
        "s=hdlrestoreparams('m678rest','/tmp/m678rest.m')",
        (2, 1))
    reg("hdldispmdlparams",
        lambda it, a: disp("hdldispmdlparams", a, False),
        "hdldispmdlparams(model[,'all'])\nپارامترهای HDL "
        "مدل را نشان می‌دهد.\n"
        "مثال: new_system('m678disp'); hdlset_param"
        "('m678disp','TargetLanguage','Verilog'); "
        "c=hdldispmdlparams('m678disp'); s=size(c,1)",
        (-1, 1))
    reg("hdldispblkparams",
        lambda it, a: disp("hdldispblkparams", a, True),
        "hdldispblkparams(block[,'all'])\nپارامترهای HDL "
        "بلاک را نشان می‌دهد.\n"
        "مثال: new_system('m678dispb'); "
        "add_block('built-in/Gain','m678dispb/G1'); "
        "hdlset_param('m678dispb/G1','SharingFactor',2); "
        "c=hdldispblkparams('m678dispb/G1'); s=size(c,1)",
        (-1, 1))
    reg("hdlcleanup", b_hdlcleanup,
        "hdlcleanup()\nهمهٔ حالت‌های تولید HDL را پاک "
        "می‌کند.\nمثال: s=hdlcleanup()>=0", (0, 1))
    reg("genhdltdb", b_genhdltdb,
        "genhdltdb(Name=Value)\nپایگاه زمان‌بندی دستگاه "
        "هدف را می‌سازد.\n"
        "مثال: r=genhdltdb('SynthesisDevicePart',"
        "'xa7a35t','TimingDatabaseDirectory',"
        "'/tmp/timingdb678'); s=exist(r.File,'file')>0",
        (-1, 1))
    reg("hdladvisor", advisor("hdladvisor",
                              "HDL Workflow Advisor"),
        "hdladvisor(model)\nHDL Workflow Advisor را باز "
        "می‌کند.\n"
        "مثال: new_system('m678adv'); r=hdladvisor"
        "('m678adv'); s=r.IsOpen", (-1, 1))
    reg("hdlcodeadvisor", advisor("hdlcodeadvisor",
                                  "HDL Code Advisor"),
        "hdlcodeadvisor(model)\nHDL Code Advisor را باز "
        "می‌کند.\n"
        "مثال: new_system('m678cadv'); r=hdlcodeadvisor"
        "('m678cadv'); s=r.IsOpen", (-1, 1))
    reg("hdllib", b_hdllib,
        "hdllib()\nبلاک‌های سازگار با تولید HDL را نشان "
        "می‌دهد.\nمثال: c=hdllib(); s=numel(c)>0", (0, 1))
    reg("hdlcoder", advisor("hdlcoder", "HDL Coder"),
        "hdlcoder()\nبرنامهٔ HDL Coder را باز می‌کند.\n"
        "مثال: r=hdlcoder(); s=r.IsOpen", (-1, 1))
    return S
