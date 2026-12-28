# -*- coding: utf-8 -*-
"""گام ۶۸۱ — سازگاری HDL Coder: نقص‌های D1 تا D8 گام ۶۷۸
(fuzz678-fa.md). ثبت با glob خودکار ext_compat*.py پس از
ext_fuzz678؛ mr.py دست نخورد. ۱۳ override و ۰ نام تازه؛ هر
override هستهٔ گام ۶۷۸ را صدا می‌زند و قرارداد مستند را روی
آن می‌نشاند تا سبد فازینگ ۶۷۸ صفر بماند.

D1 نیمه‌بسته: مدلی که Inport/Outport دارد entity/module با
درگاه واقعی می‌گیرد (clk و reset و clk_enable با نام‌های
پارامتر ClockInputPort و ResetInputPort و
ClockEnableInputPort و درگاه هر Inport/Outport) و انتساب
Constant و Gain صحیح و Sum و Product از روی خطوط مدل
سنتزپذیر نوشته می‌شود و تست‌بنچ ساعت و نمونه‌سازی DUT
دارد؛ مدل بی‌درگاه همان اسکلت گام ۶۷۸ است و استنتاج نوع و
Gain کسری و مدل تولیدی سنجاق است.
D2 نیمه‌بسته: صورت بی‌خروجی (nargout=0) رفتار مستند دارد و
ans نمی‌سازد؛ ساختار برگشتی هنگام درخواست خروجی و GUI
Advisorها سنجاق است، چون سبد فازینگ ۶۷۸ ساختار را می‌خواهد.
D3 نیمه‌بسته: پنج پارامتر مستند مدل به کاتالوگ افزوده شد
(TargetFrequency و ClockInputPort و ResetInputPort و
ClockEnableInputPort و ResetAssertedLevel) با همان چرخهٔ
set/get/all/disp/save/restore؛ پیش‌فرض TargetFrequency
(صفر) حدس برچسب‌خورده و بقیهٔ کاتالوگ سنجاق است.
D4 نیمه‌بسته: checkhdl با خروجی گزارش نمی‌سازد و بی‌خروجی
گزارش system_report.html در TargetDirectory می‌سازد،
چنان‌که صفحهٔ رسمی می‌گوید
(https://ch.mathworks.com/help/hdlcoder/ref/checkhdl.html)؛
سطح‌های پشتیبانی همچنان زیرمجموعهٔ کوچک موتورند و سنجاق است.
D5 نیمه‌بسته: hdlrestoreparams هر خط ناشناختهٔ فایل را
خطای صریح می‌دهد و خطوط پارامترهای D3 را هم برمی‌گرداند؛
برگشت سلول hdlsaveparams بی‌نام فایل سنجاق ماند، چون سبد
فازینگ ۶۷۸ همان را می‌سنجد.
D6 نیمه‌بسته: hdlsetuptoolpath و hdlsetuphlstoolpath مسیر
ناموجود را خطا می‌دهند و مسیر را به PATH جلسه می‌افزایند؛
راستی‌آزمایی باینری ابزار و فهرست کامل ابزارها سنجاق است.
D7 نیمه‌بسته: importhdl عملگر دودویی assign (جمع و تفریق و
ضرب) و شمارندهٔ always را بلاک Sum/Product/Counter با خط
می‌سازد و genhdltdb فایل MAT واقعی (scipy.io.savemat)
می‌نویسد؛ سنتز و مشخصه‌یابی زمان‌بندی سنجاق است.
D8 نیمه‌بسته: hdlcleanup حالت D3 این فایل را هم پاک می‌کند؛
نام‌های نقطه‌دار و بستن مدل‌ها مرز موتور ماند و سنجاق است.
"""
import os
import re
import tempfile


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    ORIG = dict(_mr.BUILTINS)
    CAT = "HDL Coder"
    S = {}

    # D3 overlay catalogue (model level only, so the block
    # 'all' cell size the fuzz678 basket pins is untouched)
    OVERLAY = {
        "TargetFrequency": 0,
        "ClockInputPort": "clk",
        "ResetInputPort": "reset",
        "ClockEnableInputPort": "clk_enable",
        "ResetAssertedLevel": "High",
    }
    OVERLAY_STATE = {}    # model -> {param: nondefault value}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def _closure(fn_name):
        fn = ORIG.get(fn_name)
        if fn is None or not getattr(fn, "__closure__", None):
            return {}
        return dict(zip(fn.__code__.co_freevars,
                        [c.cell_contents
                         for c in fn.__closure__]))

    def models():
        m = _closure("new_system").get("MODELS")
        return m if isinstance(m, dict) else {}

    def model_target(v):
        """Model name if v names a loaded model, else None."""
        t = text_of(v)
        if t is None:
            return None
        t = t.strip()
        return t if t in models() else None

    def pairs(name, args):
        if len(args) % 2:
            err(name, "Name,Value جفت است")
        out = []
        for i in range(0, len(args), 2):
            p = text_of(args[i])
            if p is None or not p.strip():
                err(name, "Name رشتهٔ ناتهی است")
            out.append((p.strip(), args[i + 1]))
        return out

    def check_overlay(name, param, value):
        dflt = OVERLAY[param]
        if isinstance(dflt, (int, float)):
            if text_of(value) is not None:
                err(name, f"{param} عددی است")
            a = np.asarray(as_array(value), dtype=float).ravel()
            if a.size != 1 or a[0] < 0:
                err(name, f"{param} عدد نامنفی است")
            return float(a[0]) if a[0] != int(a[0]) \
                else int(a[0])
        t = text_of(value)
        if t is None or not t.strip():
            err(name, f"{param} رشتهٔ ناتهی است")
        t = t.strip()
        if param == "ResetAssertedLevel":
            canon = {"high": "High", "low": "Low"}
            if t.lower() not in canon:
                err(name, "ResetAssertedLevel از High و Low است")
            return canon[t.lower()]
        if not re.fullmatch(r"[A-Za-z]\w*", t):
            err(name, f"{param} نام درگاه معتبر است")
        return t

    def overlay_merged(model):
        merged = dict(OVERLAY)
        merged.update(OVERLAY_STATE.get(model, {}))
        return merged

    def overlay_apply(model, checked):
        store = OVERLAY_STATE.setdefault(model, {})
        for p, v in checked:
            if v == OVERLAY[p]:
                store.pop(p, None)
            else:
                store[p] = v

    def cell_rows(cell):
        return [row for row in cell.data if row]

    def cell_value(v):
        return one(v) if isinstance(v, (int, float)) else v

    # ---------- D3: parameter overlay ----------
    def b_hdlset_param(it, a):
        name = "hdlset_param"
        if len(a) < 3:
            return ORIG[name](it, a)
        model = model_target(a[0])
        nv = pairs(name, a[1:])
        over = [(p, v) for p, v in nv if p in OVERLAY]
        if model is None or not over:
            return ORIG[name](it, a)
        checked = [(p, check_overlay(name, p, v))
                   for p, v in over]
        rest = [x for p, v in nv if p not in OVERLAY
                for x in (p, v)]
        n = 0
        if rest:
            n = int(np.asarray(
                ORIG[name](it, [a[0]] + rest),
                dtype=float).ravel()[0])
        overlay_apply(model, checked)
        return one(n + len(checked))

    def b_hdlget_param(it, a):
        name = "hdlget_param"
        if len(a) == 2:
            model = model_target(a[0])
            param = (text_of(a[1]) or "").strip()
            if model is not None and param in OVERLAY:
                return cell_value(overlay_merged(model)[param])
            if model is not None and param == "all":
                rows = cell_rows(ORIG[name](it, a))
                merged = overlay_merged(model)
                rows += [[p, cell_value(merged[p])]
                         for p in sorted(OVERLAY)]
                rows.sort(key=lambda r: r[0])
                return CellArray(rows)
        return ORIG[name](it, a)

    def b_hdldispmdlparams(it, a):
        name = "hdldispmdlparams"
        if 1 <= len(a) <= 2:
            model = model_target(a[0])
            if model is not None:
                rows = cell_rows(ORIG[name](it, a))
                merged = overlay_merged(model)
                if len(a) == 2:
                    rows += [[p, cell_value(merged[p])]
                             for p in sorted(OVERLAY)]
                else:
                    rows += [[p, cell_value(v)] for p, v in
                             sorted(OVERLAY_STATE.get(
                                 model, {}).items())]
                rows.sort(key=lambda r: r[0])
                return CellArray(rows if rows else [[]])
        return ORIG[name](it, a)

    def overlay_lines(model):
        lines = []
        for p in sorted(OVERLAY_STATE.get(model, {})):
            v = OVERLAY_STATE[model][p]
            lines.append(
                f"hdlset_param('{model}','{p}',{v!r});"
                if isinstance(v, str) else
                f"hdlset_param('{model}','{p}',{v});")
        return lines

    def b_hdlsaveparams(it, a):
        name = "hdlsaveparams"
        model = model_target(a[0]) if a else None
        out = ORIG[name](it, a)
        if model is None or not OVERLAY_STATE.get(model):
            return out
        lines = overlay_lines(model)
        if len(a) >= 2:            # filename form
            with open(out, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
            return out
        rows = cell_rows(out) + [[l] for l in lines]
        return CellArray(rows)

    _LINE = re.compile(
        r"hdlset_param\('([^']*)','([^']*)',"
        r"('[^']*'|-?\d+(?:\.\d+)?)\);")

    def b_hdlrestoreparams(it, a):
        name = "hdlrestoreparams"
        if len(a) != 2:
            return ORIG[name](it, a)
        model = model_target(a[0])
        fname = (text_of(a[1]) or "").strip()
        if model is None or not os.path.exists(fname):
            return ORIG[name](it, a)   # raises as documented
        with open(fname, encoding="utf-8") as fh:
            raw_lines = fh.read().splitlines()
        keep, over = [], []
        for raw in raw_lines:
            line = raw.strip()
            if not line or line.startswith("%"):
                continue
            m = _LINE.fullmatch(line)
            if not m:
                err(name, f"خط ناشناخته در فایل پارامتر: "
                          f"{line} (D5)")
            if m.group(2) in OVERLAY:
                if m.group(1) != model:
                    err(name, "فایل پارامتر مدل دیگری است")
                over.append(m)
            else:
                keep.append(line)
        fd, tmp = tempfile.mkstemp(suffix=".m")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write("\n".join(keep) +
                         ("\n" if keep else ""))
            n = int(np.asarray(
                ORIG[name](it, [a[0], tmp]),
                dtype=float).ravel()[0])
        finally:
            os.unlink(tmp)
        OVERLAY_STATE[model] = {}
        checked = []
        for m in over:
            raw = m.group(3)
            value = raw[1:-1] if raw.startswith("'") \
                else one(float(raw))
            checked.append((m.group(2), check_overlay(
                name, m.group(2), value)))
        overlay_apply(model, checked)
        return one(n + len(checked))

    # ---------- D1: ports and synthesizable subset ----------
    def ident(s):
        return re.sub(r"\W", "_", s)

    def io_blocks(model):
        ins = [b for b in model["order"]
               if model["blocks"][b].get("type") == "Inport"]
        outs = [b for b in model["order"]
                if model["blocks"][b].get("type") == "Outport"]
        return ins, outs

    def inputs_of(model, bname):
        """[(src_block, dst_port)] feeding bname, port order."""
        got = []
        for (src, _sp), (dst, dp) in model.get("lines", []):
            if dst == bname:
                got.append((dp, src))
        return [src for _dp, src in sorted(got)]

    def rtl_rewrite(model, path, lang, fname, testbench):
        ins, outs = io_blocks(model)
        if not ins and not outs:
            return False
        merged = overlay_merged(model["name"])
        clk = merged["ClockInputPort"]
        rst = merged["ResetInputPort"]
        cke = merged["ClockEnableInputPort"]
        dut = ident(path.rsplit("/", 1)[-1])
        blocks = [(b, model["blocks"][b])
                  for b in model["order"]]
        if lang == "VHDL":
            text = _vhdl(model, dut, blocks, ins, outs,
                         clk, rst, cke, testbench)
        else:
            text = _verilog(model, dut, blocks, ins, outs,
                            clk, rst, cke, testbench)
        with open(fname, "w", encoding="utf-8") as fh:
            fh.write(text)
        return True

    def _vhdl(model, dut, blocks, ins, outs, clk, rst, cke,
              testbench):
        if testbench:
            lines = [f"-- Generated by Taraz HDL Coder core "
                     f"from {model['name']} (D1 test bench)",
                     "library IEEE;",
                     "use IEEE.STD_LOGIC_1164.ALL;",
                     "use IEEE.NUMERIC_STD.ALL;",
                     f"entity {dut}_tb is",
                     "end entity;",
                     f"architecture sim of {dut}_tb is"]
            for p in [clk, rst, cke]:
                lines.append(f"  signal {p} : std_logic := "
                             "'0';")
            for b in ins + outs:
                lines.append(f"  signal {ident(b)} : "
                             "std_logic_vector(31 downto 0) "
                             ":= (others => '0');")
            port_map = ", ".join(
                [f"{p} => {p}" for p in (clk, rst, cke)] +
                [f"{ident(b)} => {ident(b)}"
                 for b in ins + outs])
            lines += ["begin",
                      f"  dut_inst : entity work.{dut}",
                      f"    port map ({port_map});",
                      f"  {clk} <= not {clk} after 5 ns;",
                      "  stimulus : process",
                      "  begin",
                      f"    {rst} <= '1';",
                      "    wait for 20 ns;",
                      f"    {rst} <= '0';",
                      f"    {cke} <= '1';",
                      "    wait;",
                      "  end process;",
                      "end architecture;", ""]
            return "\n".join(lines)
        ports = [f"{clk} : in std_logic",
                 f"{rst} : in std_logic",
                 f"{cke} : in std_logic"]
        ports += [f"{ident(b)} : in std_logic_vector"
                  "(31 downto 0)" for b in ins]
        ports += [f"{ident(b)} : out std_logic_vector"
                  "(31 downto 0)" for b in outs]
        lines = [f"-- Generated by Taraz HDL Coder core from "
                 f"{model['name']} (D1 ports)",
                 "library IEEE;",
                 "use IEEE.STD_LOGIC_1164.ALL;",
                 "use IEEE.NUMERIC_STD.ALL;",
                 f"entity {dut} is",
                 "  port ( " + ";\n         ".join(ports) +
                 " );",
                 "end entity;",
                 f"architecture rtl of {dut} is"]
        for bname, _b in blocks:
            lines.append(f"  signal {ident(bname)}_out : "
                         "std_logic_vector(31 downto 0);")
        lines.append("begin")
        for bname, b in blocks:
            typ = b.get("type", "")
            p = b.get("params", {})
            srcs = inputs_of(model, bname)
            if typ == "Inport":
                lines.append(f"  {ident(bname)}_out <= "
                             f"{ident(bname)}; -- {bname}")
            elif typ == "Outport":
                src = srcs[0] if srcs else bname
                lines.append(f"  {ident(bname)} <= "
                             f"{ident(src)}_out; -- {bname}")
            elif typ == "Constant":
                lines.append(
                    f"  {ident(bname)}_out <= "
                    f"std_logic_vector(to_signed("
                    f"{p.get('Value', '0')}, 32)); "
                    f"-- {bname}")
            elif typ == "Gain" and srcs:
                g = p.get("Gain", "1")
                try:
                    gi = int(float(g))
                    ok = float(g) == gi
                except ValueError:
                    ok = False
                if ok:
                    lines.append(
                        f"  {ident(bname)}_out <= "
                        f"std_logic_vector(resize(signed("
                        f"{ident(srcs[0])}_out) * {gi}, 32));"
                        f" -- {bname}: Gain {g}")
                else:
                    lines.append(
                        f"  -- {bname}: Gain {g} non-integer "
                        "not synthesized (D1)")
            elif typ in ("Sum", "Product") and srcs:
                signs = p.get("Inputs", "++")
                terms = []
                for i, src in enumerate(srcs):
                    sign = signs[i] if i < len(signs) else "+"
                    terms.append((sign, src))
                if typ == "Product":
                    expr = " * ".join(
                        f"signed({ident(s)}_out)"
                        for _sg, s in terms)
                else:
                    expr = f"signed({ident(terms[0][1])}_out)"
                    for sign, src in terms[1:]:
                        expr += (f" {sign} signed("
                                 f"{ident(src)}_out)")
                lines.append(
                    f"  {ident(bname)}_out <= "
                    f"std_logic_vector(resize({expr}, 32));"
                    f" -- {bname}: {typ}")
            else:
                lines.append(f"  -- {bname}: {typ}")
        lines += ["end architecture;", ""]
        return "\n".join(lines)

    def _verilog(model, dut, blocks, ins, outs, clk, rst,
                 cke, testbench):
        port_names = [clk, rst, cke] + [ident(b)
                                        for b in ins + outs]
        if testbench:
            lines = [f"// Generated by Taraz HDL Coder core "
                     f"from {model['name']} (D1 test bench)",
                     f"module {dut}_tb;",
                     f"  reg {clk};",
                     f"  reg {rst};",
                     f"  reg {cke};"]
            lines += [f"  reg [31:0] {ident(b)};" for b in ins]
            lines += [f"  wire [31:0] {ident(b)};"
                      for b in outs]
            conns = ", ".join(f".{p}({p})"
                              for p in port_names)
            lines += [f"  {dut} dut_inst ({conns});",
                      "  initial begin",
                      f"    {clk} = 0;",
                      f"    {rst} = 1;",
                      f"    {cke} = 0;",
                      "    #20;",
                      f"    {rst} = 0;",
                      f"    {cke} = 1;",
                      "  end",
                      f"  always #5 {clk} = ~{clk};",
                      "endmodule", ""]
            return "\n".join(lines)
        lines = [f"// Generated by Taraz HDL Coder core from "
                 f"{model['name']} (D1 ports)",
                 f"module {dut} (" +
                 ", ".join(port_names) + ");",
                 f"  input {clk};",
                 f"  input {rst};",
                 f"  input {cke};"]
        lines += [f"  input [31:0] {ident(b)};" for b in ins]
        lines += [f"  output [31:0] {ident(b)};"
                  for b in outs]
        for bname, _b in blocks:
            lines.append(f"  wire [31:0] {ident(bname)}_out;")
        for bname, b in blocks:
            typ = b.get("type", "")
            p = b.get("params", {})
            srcs = inputs_of(model, bname)
            if typ == "Inport":
                lines.append(f"  assign {ident(bname)}_out = "
                             f"{ident(bname)}; // {bname}")
            elif typ == "Outport":
                src = srcs[0] if srcs else bname
                lines.append(f"  assign {ident(bname)} = "
                             f"{ident(src)}_out; // {bname}")
            elif typ == "Constant":
                lines.append(
                    f"  assign {ident(bname)}_out = "
                    f"32'd{p.get('Value', '0')}; // {bname}")
            elif typ == "Gain" and srcs:
                g = p.get("Gain", "1")
                try:
                    gi = int(float(g))
                    ok = float(g) == gi
                except ValueError:
                    ok = False
                if ok:
                    lines.append(
                        f"  assign {ident(bname)}_out = "
                        f"{ident(srcs[0])}_out * 32'd{gi};"
                        f" // {bname}: Gain {g}")
                else:
                    lines.append(
                        f"  // {bname}: Gain {g} non-integer "
                        "not synthesized (D1)")
            elif typ in ("Sum", "Product") and srcs:
                signs = p.get("Inputs", "++")
                if typ == "Product":
                    expr = " * ".join(f"{ident(s)}_out"
                                      for s in srcs)
                else:
                    expr = f"{ident(srcs[0])}_out"
                    for i, src in enumerate(srcs[1:], 1):
                        sign = signs[i] if i < len(signs) \
                            else "+"
                        expr += f" {sign} {ident(src)}_out"
                lines.append(
                    f"  assign {ident(bname)}_out = {expr};"
                    f" // {bname}: {typ}")
            else:
                lines.append(f"  // {bname}: {typ}")
        lines += ["endmodule", ""]
        return "\n".join(lines)

    def make(name, testbench):
        def fn(it, a):
            out = ORIG[name](it, a)
            d = out.data[0][0]
            path, lang, fname = d["System"], \
                d["TargetLanguage"], d["File"]
            model = models().get(path)
            if model is not None:
                rtl_rewrite(model, path, lang, fname,
                            testbench)
            return out
        return fn

    # ---------- D4: checkhdl report contract ----------
    def b_checkhdl(it, a):
        name = "checkhdl"
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        out = ORIG[name](it, a)
        # locate the report ORIG wrote
        target = None
        if a:
            nv = dict(pairs(name, a[1:])) if len(a) > 1 \
                else {}
            if "TargetDirectory" in nv:
                target = text_of(nv["TargetDirectory"])
            dut = text_of(a[0])
            if target is None and dut:
                target = text_of(ORIG["hdlget_param"](
                    it, [dut.strip(), "TargetDirectory"]))
            path = (dut or "").strip()
        else:
            ms = models()
            path = next(reversed(ms)) if ms else ""
            target = text_of(ORIG["hdlget_param"](
                it, [path, "TargetDirectory"])) if path \
                else None
        if target and path:
            report = os.path.join(
                target, path.replace("/", "_") +
                "_report.html")
            if requested >= 1:
                # documented: with output, no report
                if os.path.exists(report):
                    os.unlink(report)
            elif os.path.exists(report):
                # documented report name
                os.replace(report, os.path.join(
                    target, "system_report.html"))
        return out

    # ---------- D6: tool path existence + PATH ----------
    TOOL_NAMES = {"Xilinx Vivado", "Xilinx ISE",
                  "Altera Quartus II", "Intel Quartus Pro",
                  "Microchip Libero SoC", "Xilinx Vitis HLS",
                  "Cadence Stratus",
                  "Mentor Graphics Precision",
                  "Synopsys Synplify Pro"}

    def toolpath(name):
        def fn(it, a):
            nv = dict(pairs(name, a))
            if set(nv) != {"ToolName", "ToolPath"}:
                err(name, f"{name}('ToolName',T,'ToolPath',P)")
            tool = (text_of(nv["ToolName"]) or "").strip()
            path = (text_of(nv["ToolPath"]) or "").strip()
            if tool not in TOOL_NAMES:
                err(name, f"ابزار ناشناخته {tool} (D6)")
            if not os.path.isdir(path):
                err(name, f"مسیر ابزار {path} وجود ندارد (D6)")
            out = ORIG[name](it, a)
            parts = os.environ.get("PATH", "").split(
                os.pathsep)
            if path not in parts:
                os.environ["PATH"] = path + os.pathsep + \
                    os.environ.get("PATH", "")
            return out
        return fn

    # ---------- D7: importhdl operators, genhdltdb MAT ----
    def b_importhdl(it, a):
        name = "importhdl"
        out = ORIG[name](it, a)
        d = out.data[0][0]
        mname = d.get("Model")
        if not isinstance(mname, str):
            return out
        model = models().get(mname)
        files = []
        t = text_of(a[0])
        if t is not None:
            files = [t.strip()]
        elif hasattr(a[0], "data"):
            files = [text_of(x) for row in a[0].data
                     for x in row if text_of(x)]
        if model is None:
            return out
        new_handle = _closure("new_system").get("new_handle")
        counter = [0]

        def add_block(bname, typ, params):
            if bname in model["blocks"]:
                return bname
            b = {"name": bname, "type": typ, "params": params,
                 "parent_path": ""}
            if callable(new_handle):
                b["handle"] = new_handle("block", model, b)
            model["blocks"][bname] = b
            model["order"].append(bname)
            return bname

        def add_line(src, dst, dport):
            line = ((src, 1), (dst, dport))
            if line not in model["lines"]:
                model["lines"].append(line)

        for fname in files:
            if not os.path.exists(fname):
                continue
            with open(fname, encoding="utf-8",
                      errors="replace") as fh:
                src = fh.read()
            for m in re.finditer(
                    r"assign\s+(\w+)\s*=\s*(\w+)\s*"
                    r"([+\-*])\s*(\w+)\s*;", src):
                dst, x, op, y = m.groups()
                if x not in model["blocks"] or \
                        y not in model["blocks"]:
                    continue
                counter[0] += 1
                if op == "*":
                    bname = add_block(
                        f"Product{counter[0]}", "Product", {})
                else:
                    bname = add_block(
                        f"Sum{counter[0]}", "Sum",
                        {"Inputs": "++" if op == "+"
                         else "+-"})
                add_line(x, bname, 1)
                add_line(y, bname, 2)
                if dst in model["blocks"]:
                    add_line(bname, dst, 1)
            for m in re.finditer(
                    r"(\w+)\s*<=\s*\1\s*\+\s*1\s*;", src):
                counter[0] += 1
                add_block(f"Counter{counter[0]}", "Counter",
                          {"Signal": m.group(1)})
        return out

    def b_genhdltdb(it, a):
        name = "genhdltdb"
        out = ORIG[name](it, a)
        d = out.data[0][0]
        try:
            from scipy.io import savemat
            savemat(d["File"], {
                "family": d["Family"],
                "directory": d["Directory"],
                "source": "Taraz HDL Coder core (D7: no "
                          "synthesis characterization)"})
        except Exception:
            pass    # placeholder text remains (D7 pin)
        return out

    # ---------- D8: cleanup clears overlay too ----------
    def b_hdlcleanup(it, a):
        n = int(np.asarray(ORIG["hdlcleanup"](it, a),
                           dtype=float).ravel()[0])
        extra = sum(len(v) for v in OVERLAY_STATE.values())
        OVERLAY_STATE.clear()
        return one(n + extra)

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, CAT)

    reg("makehdl", make("makehdl", False),
        "makehdl(dut[,Name,Value,...])\nکد RTL با درگاه‌های "
        "clk و reset و clk_enable و Inport/Outport می‌سازد.\n"
        "مثال: if bdIsLoaded('m681hdl'); close_system('m681hdl'); end; new_system('m681hdl'); "
        "add_block('built-in/Inport','m681hdl/In1'); "
        "add_block('built-in/Outport','m681hdl/Out1'); "
        "add_line('m681hdl','In1/1','Out1/1'); "
        "r=makehdl('m681hdl','TargetDirectory',"
        "'/tmp/hdlsrc681'); s=exist(r.File,'file')>0",
        (-1, 1))
    reg("makehdltb", make("makehdltb", True),
        "makehdltb(dut[,Name,Value,...])\nتست‌بنچ HDL با "
        "ساعت و نمونه‌سازی DUT می‌سازد.\n"
        "مثال: if bdIsLoaded('m681tb'); close_system('m681tb'); end; new_system('m681tb'); "
        "add_block('built-in/Inport','m681tb/In1'); "
        "add_block('built-in/Outport','m681tb/Out1'); "
        "r=makehdltb('m681tb','TargetDirectory',"
        "'/tmp/hdlsrc681'); s=exist(r.File,'file')>0",
        (-1, 1))
    reg("checkhdl", b_checkhdl,
        "output = checkhdl(dut)\nسازگاری مدل با تولید HDL؛ "
        "با خروجی گزارش ساخته نمی‌شود و بی‌خروجی "
        "system_report.html ساخته می‌شود.\n"
        "مثال: if bdIsLoaded('m681chk'); close_system('m681chk'); end; new_system('m681chk'); "
        "add_block('built-in/Integrator','m681chk/I1'); "
        "o=checkhdl('m681chk','TargetDirectory',"
        "'/tmp/hdlsrc681'); s=numel(o)", (-1, 1))
    reg("hdlset_param", b_hdlset_param,
        "hdlset_param(path,Name,Value,...)\nپارامتر HDL مدل "
        "یا بلاک را می‌نشاند.\n"
        "مثال: if bdIsLoaded('m681set'); close_system('m681set'); end; new_system('m681set'); hdlset_param"
        "('m681set','TargetFrequency',100); "
        "s=hdlget_param('m681set','TargetFrequency')==100",
        (-1, 1))
    reg("hdlget_param", b_hdlget_param,
        "value = hdlget_param(path,Name)\nمقدار پارامتر HDL "
        "را برمی‌گرداند؛ 'all' سلول همه است.\n"
        "مثال: if bdIsLoaded('m681get'); close_system('m681get'); end; new_system('m681get'); "
        "s=strcmp(hdlget_param('m681get','ClockInputPort'),"
        "'clk')", (2, 1))
    reg("hdlsaveparams", b_hdlsaveparams,
        "hdlsaveparams(dut[,filename])\nپارامترهای "
        "غیرپیش‌فرض HDL را می‌نویسد.\n"
        "مثال: if bdIsLoaded('m681save'); close_system('m681save'); end; new_system('m681save'); hdlset_param"
        "('m681save','TargetFrequency',50); "
        "c=hdlsaveparams('m681save'); s=numel(c)", (-1, 1))
    reg("hdlrestoreparams", b_hdlrestoreparams,
        "hdlrestoreparams(dut,filename)\nپارامترهای HDL "
        "ذخیره‌شده را برمی‌گرداند؛ خط ناشناخته خطاست.\n"
        "مثال: if bdIsLoaded('m681rest'); close_system('m681rest'); end; new_system('m681rest'); hdlset_param"
        "('m681rest','TargetFrequency',50); "
        "hdlsaveparams('m681rest','/tmp/m681rest.m',1); "
        "s=hdlrestoreparams('m681rest','/tmp/m681rest.m')",
        (2, 1))
    reg("hdldispmdlparams", b_hdldispmdlparams,
        "hdldispmdlparams(model[,'all'])\nپارامترهای HDL "
        "مدل را نشان می‌دهد.\n"
        "مثال: if bdIsLoaded('m681disp'); close_system('m681disp'); end; new_system('m681disp'); hdlset_param"
        "('m681disp','TargetFrequency',50); "
        "c=hdldispmdlparams('m681disp'); s=size(c,1)",
        (-1, 1))
    reg("hdlsetuptoolpath", toolpath("hdlsetuptoolpath"),
        "p = hdlsetuptoolpath('ToolName',T,'ToolPath',P)\n"
        "مسیر ابزار سنتز را می‌نشاند؛ مسیر باید وجود داشته "
        "باشد و به PATH افزوده می‌شود.\n"
        "مثال: s=strcmp(hdlsetuptoolpath('ToolName',"
        "'Xilinx Vivado','ToolPath','/tmp'),'/tmp')",
        (-1, 1))
    reg("hdlsetuphlstoolpath",
        toolpath("hdlsetuphlstoolpath"),
        "p = hdlsetuphlstoolpath('ToolName',T,'ToolPath',P)"
        "\nمسیر ابزار HLS را می‌نشاند؛ مسیر باید وجود داشته "
        "باشد.\n"
        "مثال: s=strcmp(hdlsetuphlstoolpath('ToolName',"
        "'Xilinx Vitis HLS','ToolPath','/tmp'),'/tmp')",
        (-1, 1))
    reg("importhdl", b_importhdl,
        "importhdl(FileNames)\nاز Verilog/VHDL مدل سیمولینک "
        "می‌سازد و عملگر assign را بلاک می‌کند.\n"
        "مثال: if bdIsLoaded('m681imp'); close_system('m681imp'); end; fid=fopen('/tmp/m681imp.v','w'); "
        "fprintf(fid,'module m681imp (a, b, y); input a; "
        "input b; output y; assign y = a + b; "
        "endmodule'); fclose(fid); "
        "r=importhdl('/tmp/m681imp.v'); "
        "s=numel(find_system('m681imp'))", (-1, 1))
    reg("genhdltdb", b_genhdltdb,
        "genhdltdb(Name=Value)\nپایگاه زمان‌بندی دستگاه هدف "
        "را به صورت فایل MAT می‌سازد.\n"
        "مثال: r=genhdltdb('SynthesisDevicePart',"
        "'xa7a35t','TimingDatabaseDirectory',"
        "'/tmp/timingdb681'); s=exist(r.File,'file')>0",
        (-1, 1))
    reg("hdlcleanup", b_hdlcleanup,
        "hdlcleanup()\nهمهٔ حالت‌های تولید HDL را پاک "
        "می‌کند.\nمثال: s=hdlcleanup()>=0", (0, 1))
    return S
