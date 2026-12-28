"""گام ۳۸۶ — نام نبودهٔ خانوادهٔ بهینه‌سازی (Lane 2).

شاهد (fuzz386_optim.py، سه بذر 386386 و 2718 و 42): فازینگ
دیفرانسیلی حل‌گرهای بهینه‌سازی در برابر SciPy و مرجع دقیق و
قرارداد مستند MathWorks؛ تنها نام مستند غایب optimizableVariable
بود و همین‌جا ساخته شد. نقص‌های هستهٔ مانده در fuzz386-fa.md
فهرست‌اند و این ماژول نام موجود را override نمی‌کند.

قرارداد optimizableVariable(name,range,...): ویژگی‌های Name و
Range و Type (پیش‌فرض 'real'، یا 'integer' یا 'categorical') و
Transform (پیش‌فرض 'none'، یا 'log' برای real با بازهٔ مثبت) و
Optimize (پیش‌فرض true). برای categorical، range سلول رشته‌های
رده‌هاست؛ برای real و integer بردار [lo hi] با lo<hi متناهی.
در تراز ساختار ساده برمی‌گردد (چون bayesopt صورت مستند
bayesopt(fun,vars) را هنوز نمی‌پذیرد — نقص D5 کاتالوگ).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]

    def err(msg):
        raise EvalError("optimizableVariable: " + msg)

    def optimizable_variable(it, args):
        if len(args) < 2 or len(args) % 2:
            err("optimizableVariable(name,range,...) لازم است")
        name = H["text_of"](args[0])
        if name is None or not name.strip():
            err("name رشتهٔ ناتهی است")
        name = name.strip()
        opts = {"type": "real", "transform": "none",
                "optimize": True}
        for i in range(2, len(args), 2):
            key = H["text_of"](args[i])
            if key is None or key.strip().lower() not in opts:
                err("گزینه یکی از Type و Transform و Optimize است")
            key = key.strip().lower()
            if key == "optimize":
                val = np.asarray(args[i + 1])
                if val.size != 1:
                    err("Optimize اسکالر منطقی است")
                opts[key] = bool(val.ravel()[0])
            else:
                val = H["text_of"](args[i + 1])
                if val is None:
                    err(f"{key} رشته است")
                opts[key] = val.strip().lower()
        if opts["type"] not in ("real", "integer", "categorical"):
            err("Type یکی از real و integer و categorical است")
        if opts["transform"] not in ("none", "log"):
            err("Transform یکی از none و log است")
        if opts["transform"] == "log" and opts["type"] != "real":
            err("Transform=log فقط برای Type=real است")
        if opts["type"] == "categorical":
            raw = args[1]
            if isinstance(raw, CellArray):
                cats = [H["text_of"](c) for row in raw.data
                        for c in row]
            else:
                cats = [H["text_of"](raw)]
            if not cats or any(c is None or not c for c in cats):
                err("range برای categorical سلول رشتهٔ رده‌هاست")
            if len(set(cats)) != len(cats):
                err("رده‌های categorical باید یکتا باشند")
            rng = CellArray([list(cats)])
        else:
            vals = np.asarray(args[1], dtype=float).ravel()
            if vals.size != 2 or not np.all(np.isfinite(vals)) \
                    or not vals[0] < vals[1]:
                err("range بردار [lo hi] متناهی با lo<hi است")
            if opts["transform"] == "log" and vals[0] <= 0:
                err("Transform=log بازهٔ مثبت می‌خواهد")
            rng = np.array([[vals[0], vals[1]]])
        fields = {
            "Name": name,
            "Range": rng,
            "Type": opts["type"],
            "Transform": opts["transform"],
            "Optimize": np.array([[opts["optimize"]]], dtype=bool),
        }
        return StructArray(list(fields), [[fields]])

    S = {}

    def add(name, fn, help_text, arity, cat):
        S[name] = (fn, help_text, arity, cat)

    add("optimizableVariable", optimizable_variable,
        "v = optimizableVariable(name, range) یا "
        "optimizableVariable(name, range, 'Type', 'integer'|"
        "'categorical', 'Transform', 'log', 'Optimize', false) — "
        "متغیر بهینه‌سازی برای bayesopt با ویژگی‌های Name و Range "
        "و Type و Transform و Optimize.\n"
        "مثال: v = optimizableVariable('alpha', [0 5])",
        (-1, 1), "بهینه‌سازی")
    return S
