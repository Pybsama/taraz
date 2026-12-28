"""گام ۷۲۶ — هستهٔ Parallel Computing Toolbox (لاین ۲).

نامزدها با grep در PHASES-fa.md سنجیده شدند: Powertrain
Blockset و Parallel Computing Toolbox و OPC Toolbox و
ThingSpeak صفر اشاره و Video یک اشاره داشت. Powertrain
Blockset در سند رسمی تقریباً سراسر بلوک‌های Simulink و
اپ Virtual Vehicle Composer است و بیست نام سادهٔ مستند
تازه نمی‌داد، پس رد شد و Parallel Computing Toolbox
برگزیده شد. غیبت هر ۵۵ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۷۱۴ و
با لاین‌های موازی در حرکت؛ افزودهٔ این فایل دقیقاً ۵۵
است). قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
parpool و gcp با 'nocreate' و ویژگی‌های Connected و
NumWorkers و AttachedFiles و IdleTimeout و SpmdEnabled،
parfeval با اجرای سریال بی‌استخر و State و fetchOutputs و
fetchNext و afterEach و afterAll، batch و createJob و
createTask و submit و fetchOutputs با حالت‌های pending و
finished، distributed و codistributed و codistributor1d
با Dimension و Partition، خانوادهٔ spmd و نام‌های کهنهٔ
lab و gcat و gop و gplus که سند رسمی بازنام‌گذاری‌شان را
ثبت کرده، ticBytes و tocBytes، parforOptions با
MaxNumWorkers و RangePartitionMethod و SubrangeSize، و
getCurrentTask و getCurrentJob و getCurrentCluster که روی
کلاینت double خالی می‌دهند. اجرا در تراز سریال است:
استخر و کارگر واقعی نیست، پس parfeval و batch و submit
همان‌جا اجرا می‌شوند و spmd روی کلاینت با یک کارگر
(شاخص ۱ از ۱) معنا دارد؛ این مرز در fuzz726-fa.md با
D1 تا D8 ثبت است و عدد ساختگی گذاشته نشد. نام‌های
نقطه‌دار parallel.* ساخته نشدند. سیم‌کشی با glob خودکار
ext_*.py در mr.py است؛ mr.py دست نخورد.
"""


def register(H):
    import os
    import time

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Parallel Computing Toolbox"

    # registry: structs are value snapshots carrying an ID;
    # live state (pool, jobs, futures, mailbox) sits here
    S = {"pool": None, "objs": {}, "next": 1, "mail": []}

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def sc(x):
        return np.array([[float(x)]])

    def lg(x):
        return np.array([[bool(x)]])

    def row(x):
        return np.asarray(x, dtype=float).reshape(1, -1)

    def empty():
        return np.empty((0, 0))

    def num(name, v, what):
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")
        return a

    def scalar(name, v, what, lo=None, integer=False):
        a = num(name, v, what)
        if a.size != 1 or not np.isfinite(a.ravel()[0]):
            err(name, f"{what} اسکالر متناهی باشد")
        x = float(a.ravel()[0])
        if integer and x != int(x):
            err(name, f"{what} عدد صحیح باشد")
        if lo is not None and x < lo:
            err(name, f"{what} دست‌کم {lo} باشد، {x} آمد")
        return int(x) if integer else x

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def is_struct(v):
        return isinstance(v, StructArray)

    def cell_items(v):
        if isinstance(v, CellArray):
            return [v.data[i][j] for i in range(v.shape[0])
                    for j in range(v.shape[1])]
        return None

    def cell_of(items, ncols=None):
        if ncols is None:
            return CellArray([list(items)]) if items \
                else CellArray([])
        rows = [list(items[i:i + ncols])
                for i in range(0, len(items), ncols)]
        return CellArray(rows)

    def texts(name, v, what):
        t = text_of(v)
        if t is not None:
            return [t]
        items = cell_items(v)
        if items is not None and all(
                text_of(x) is not None for x in items):
            return [text_of(x) for x in items]
        err(name, f"{what} متن یا سلول متن باشد")

    def parse_nv(name, a, allowed):
        pos, nv, i = [], {}, 0
        while i < len(a):
            t = text_of(a[i])
            if t is not None and t.strip().lower() in allowed:
                if i + 1 >= len(a):
                    err(name, f"مقدار {t} نیست")
                nv[t.strip().lower()] = a[i + 1]
                i += 2
            elif t is not None and pos and \
                    len(pos) >= 1 and i > 0 and \
                    text_of(a[i - 1]) is None and \
                    _nv_started(a, i, allowed):
                err(name, f"آرگومان نام-مقدار '{t}' مستند نیست")
            else:
                pos.append(a[i])
                i += 1
        return pos, nv

    def _nv_started(a, i, allowed):
        return any(text_of(x) is not None
                   and text_of(x).strip().lower() in allowed
                   for x in a[:i])

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

    def struct(fields, d):
        return StructArray(fields, [[d]])

    def kind_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            rec = S["objs"].get(
                int(np.asarray(v.data[0][0]["ID"],
                               dtype=float).ravel()[0]))
            return rec
        return None

    def call(it, name, fcn, args, nout):
        if not is_handle(fcn):
            err(name, "تابع باید function handle باشد")
        out = it.call_handle(fcn, list(args), max(nout, 1))
        outs = list(out) if type(out).__name__ == "MultiOut" \
            else [out]
        if nout == 0:
            return []
        if len(outs) < nout:
            err(name, "تابع خروجی کافی برنگرداند")
        return outs[:nout]

    def cpu_count():
        try:
            return max(1, len(os.sched_getaffinity(0)))
        except Exception:
            return max(1, os.cpu_count() or 1)

    # ---------- cluster / pool ----------
    CLUSTER_F = ["Profile", "NumWorkers", "NumThreads",
                 "Modified", "Jobs"]
    POOL_F = ["ID", "Connected", "NumWorkers", "Cluster",
              "AttachedFiles", "IdleTimeout", "SpmdEnabled",
              "AutoAddClientPath"]

    def cluster_struct(profile):
        return struct(CLUSTER_F, {
            "Profile": profile, "NumWorkers": sc(cpu_count()),
            "NumThreads": sc(1), "Modified": lg(False),
            "Jobs": CellArray([])})

    def parcluster(it, a):
        need("parcluster", a, 0, 1)
        profile = "Processes"
        if a:
            t = text_of(a[0])
            if t is None:
                err("parcluster", "نام پروفایل متن باشد")
            profile = t
        if profile not in ("Processes", "Threads", "local"):
            err("parcluster",
                f"پروفایل '{profile}' در تراز نیست")
        return cluster_struct(profile)

    def pool_struct(rec):
        return struct(POOL_F, {
            "ID": sc(rec["id"]), "Connected": lg(True),
            "NumWorkers": sc(rec["n"]),
            "Cluster": rec["profile"],
            "AttachedFiles": cell_of(rec["attached"]),
            "IdleTimeout": sc(rec["idle"]),
            "SpmdEnabled": lg(rec["spmd"]),
            "AutoAddClientPath": lg(True)})

    def make_pool(profile, n, attached, idle=30, spmd=True):
        rec = {"kind": "pool", "id": new_id(), "n": n,
               "profile": profile, "attached": list(attached),
               "idle": idle, "spmd": spmd}
        S["objs"][rec["id"]] = rec
        S["pool"] = rec
        return pool_struct(rec)

    def parpool(it, a):
        pos, nv = parse_nv("parpool", a,
                           {"attachedfiles", "idletimeout",
                            "spmdenabled",
                            "autoaddclientpath"})
        profile, n = "Processes", None
        for v in pos:
            t = text_of(v)
            if t is not None:
                if t not in ("Processes", "Threads",
                              "local"):
                    err("parpool",
                        f"پروفایل '{t}' در تراز نیست")
                profile = t
            elif is_struct(v) and "Profile" in v.fields:
                profile = v.data[0][0]["Profile"]
            else:
                arr = num("parpool", v, "poolsize").ravel()
                if arr.size == 1:
                    n = scalar("parpool", v, "poolsize",
                               lo=1, integer=True)
                elif arr.size == 2 and np.all(
                        arr == np.floor(arr)) \
                        and 1 <= arr[0] <= arr[1]:
                    n = int(arr[1])  # range: upper end
                else:
                    err("parpool",
                        "poolsize عدد صحیح مثبت یا بازه باشد")
        if n is None:
            n = cpu_count()
        attached = texts("parpool", nv["attachedfiles"],
                         "AttachedFiles") \
            if "attachedfiles" in nv else []
        idle = scalar("parpool", nv["idletimeout"],
                      "IdleTimeout", lo=0) \
            if "idletimeout" in nv else 30
        spmd = bool(scalar("parpool", nv["spmdenabled"],
                           "SpmdEnabled")) \
            if "spmdenabled" in nv else True
        return make_pool(profile, n, attached, idle, spmd)

    def gcp(it, a):
        need("gcp", a, 0, 1)
        if a:
            t = text_of(a[0])
            if t is None or t.strip().lower() != "nocreate":
                err("gcp", "تنها گزینهٔ مستند 'nocreate' است")
            if S["pool"] is None:
                return empty()
            return pool_struct(S["pool"])
        if S["pool"] is None:
            return make_pool("Processes", cpu_count(), [])
        return pool_struct(S["pool"])

    def pool_rec(name, v):
        rec = kind_of(v)
        if rec is None or rec["kind"] != "pool":
            err(name, "استخر موازی لازم است")
        return rec

    def add_attached(it, a):
        need("addAttachedFiles", a, 2, 2)
        rec = pool_rec("addAttachedFiles", a[0])
        for f in texts("addAttachedFiles", a[1], "files"):
            if f not in rec["attached"]:
                rec["attached"].append(f)
        return pool_struct(rec)

    def update_attached(it, a):
        need("updateAttachedFiles", a, 1, 1)
        return pool_struct(pool_rec("updateAttachedFiles",
                                    a[0]))

    def delete_attached(it, a):
        need("deleteAttachedFiles", a, 2, 2)
        rec = pool_rec("deleteAttachedFiles", a[0])
        drop = texts("deleteAttachedFiles", a[1], "files")
        rec["attached"] = [f for f in rec["attached"]
                           if f not in drop]
        return pool_struct(rec)

    def list_auto(it, a):
        need("listAutoAttachedFiles", a, 1, 1)
        if kind_of(a[0]) is None:
            err("listAutoAttachedFiles",
                "استخر یا کار یا وظیفه لازم است")
        return CellArray([])  # no auto-attach analysis

    # ---------- futures ----------
    FUT_F = ["ID", "State", "Read", "OutputArguments",
             "Error"]

    def future_struct(rec):
        return struct(FUT_F, {
            "ID": sc(rec["id"]), "State": rec["state"],
            "Read": lg(rec["read"]),
            "OutputArguments": rec["out_cell"],
            "Error": rec["error"]})

    def make_future(it, name, fcn, nout, args, kind="feval",
                    workers=1):
        if not is_handle(fcn):
            err(name, "تابع باید function handle باشد")
        rec = {"kind": kind, "id": new_id(),
               "state": "finished", "read": False,
               "outs": [], "error": "", "nout": nout}
        try:
            if kind == "onall":
                per = [call(it, name, fcn, args, nout)
                       for _ in range(workers)]
                rec["outs"] = per
                rec["out_cell"] = cell_of(
                    [cell_of(o) for o in per])
            else:
                rec["outs"] = call(it, name, fcn, args, nout)
                rec["out_cell"] = cell_of(rec["outs"])
        except Exception as ex:  # failed future, documented
            rec["state"] = "failed"
            rec["error"] = str(ex)
            rec["out_cell"] = CellArray([])
        S["objs"][rec["id"]] = rec
        return rec

    def split_pool_arg(name, a):
        # parfeval(pool,fcn,nout,...) vs parfeval(fcn,nout,...)
        if a and (is_struct(a[0]) or
                  (isinstance(a[0], np.ndarray)
                   and a[0].size == 0)):
            if is_struct(a[0]):
                pool_rec(name, a[0])
            return a[1:]
        return a

    def parfeval(it, a):
        a = split_pool_arg("parfeval", a)
        need("parfeval", a, 2)
        nout = scalar("parfeval", a[1], "numout", lo=0,
                      integer=True)
        rec = make_future(it, "parfeval", a[0], nout, a[2:])
        return future_struct(rec)

    def parfeval_on_all(it, a):
        a = split_pool_arg("parfevalOnAll", a)
        need("parfevalOnAll", a, 2)
        nout = scalar("parfevalOnAll", a[1], "numout", lo=0,
                      integer=True)
        workers = S["pool"]["n"] if S["pool"] else 1
        rec = make_future(it, "parfevalOnAll", a[0], nout,
                          a[2:], kind="onall",
                          workers=workers)
        return future_struct(rec)

    def future_recs(name, v):
        if not is_struct(v) or "State" not in v.fields:
            err(name, "Future لازم است")
        recs = []
        for i in range(v.shape[0]):
            for j in range(v.shape[1]):
                r = kind_of(struct(v.fields,
                                   v.data[i][j]))
                if r is None or r["kind"] not in (
                        "feval", "onall", "aftereach",
                        "afterall"):
                    err(name, "Future لازم است")
                recs.append(r)
        return recs

    def fetch_outputs(it, a):
        need("fetchOutputs", a, 1, 1)
        rec = kind_of(a[0])
        if rec is not None and rec["kind"] == "job":
            if rec["state"] != "finished":
                err("fetchOutputs",
                    "کار در حالت 'finished' نیست")
            tasks = rec["tasks"]
            ncols = max([len(t["outs"]) for t in tasks],
                        default=0)
            rows = []
            for t in tasks:
                if t["state"] == "failed":
                    err("fetchOutputs",
                        f"وظیفه خطا داد: {t['error']}")
                rows.append(list(t["outs"])
                            + [empty()] * (ncols
                                           - len(t["outs"])))
            return CellArray(rows) if rows else CellArray([])
        if rec is not None and rec["kind"] == "task":
            if rec["state"] != "finished":
                err("fetchOutputs", "وظیفه تمام نشده است")
            return multi_out(it, list(rec["outs"])
                             or [empty()])
        recs = future_recs("fetchOutputs", a[0])
        if len(recs) > 1:
            return cell_of([cell_of(r["outs"])
                            if r["kind"] != "onall"
                            else r["out_cell"]
                            for r in recs])
        r = recs[0]
        if r["state"] == "failed":
            err("fetchOutputs", f"Future خطا داد: {r['error']}")
        if r["state"] == "cancelled":
            err("fetchOutputs", "Future لغو شده است")
        r["read"] = True
        if r["kind"] == "onall":
            return r["out_cell"]
        return multi_out(it, list(r["outs"]) or [empty()])

    def fetch_next(it, a):
        need("fetchNext", a, 1, 2)
        recs = future_recs("fetchNext", a[0])
        for idx, r in enumerate(recs, start=1):
            if not r["read"] and r["state"] == "finished":
                r["read"] = True
                return multi_out(it, [sc(idx)]
                                 + list(r["outs"]))
        err("fetchNext", "خروجی خوانده‌نشده‌ای نیست")

    def cancel(it, a):
        need("cancel", a, 1, 1)
        rec = kind_of(a[0])
        if rec is None:
            err("cancel", "Future یا کار یا وظیفه لازم است")
        if rec["state"] in ("pending", "queued",
                            "running"):
            rec["state"] = "cancelled"
        if rec["kind"] in ("feval", "onall", "aftereach",
                           "afterall"):
            return future_struct(rec)
        if rec["kind"] == "job":
            return job_struct(rec)
        return task_struct(rec)

    def after_each(it, a):
        need("afterEach", a, 3, 3)
        recs = future_recs("afterEach", a[0])
        nout = scalar("afterEach", a[2], "numout", lo=0,
                      integer=True)
        made = [make_future(it, "afterEach", a[1], nout,
                            r["outs"], kind="aftereach")
                for r in recs]
        return StructArray(FUT_F, [[
            future_struct(r).data[0][0] for r in made]])

    def after_all(it, a):
        need("afterAll", a, 3, 3)
        recs = future_recs("afterAll", a[0])
        nout = scalar("afterAll", a[2], "numout", lo=0,
                      integer=True)
        firsts = [r["outs"][0] if r["outs"] else empty()
                  for r in recs]
        if len(firsts) == 1:
            combined = firsts[0]
        elif firsts and all(isinstance(x, np.ndarray)
                            and x.size == 1 for x in firsts):
            combined = row([float(np.asarray(x).ravel()[0])
                            for x in firsts])
        else:
            combined = cell_of(firsts)
        rec = make_future(it, "afterAll", a[1], nout,
                          [combined], kind="afterall")
        return future_struct(rec)

    # ---------- jobs / tasks ----------
    JOB_F = ["ID", "Type", "State", "Name", "Tasks",
             "NumWorkersRange", "AttachedFiles",
             "AutoAttachFiles"]
    TASK_F = ["ID", "State", "Function", "OutputArguments",
              "Error"]

    def task_struct(rec):
        return struct(TASK_F, {
            "ID": sc(rec["id"]), "State": rec["state"],
            "Function": rec["fname"],
            "OutputArguments": cell_of(rec["outs"]),
            "Error": rec["error"]})

    def job_struct(rec):
        tasks = StructArray(TASK_F, [[
            task_struct(t).data[0][0] for t in rec["tasks"]]]) \
            if rec["tasks"] else CellArray([])
        return struct(JOB_F, {
            "ID": sc(rec["id"]), "Type": rec["type"],
            "State": rec["state"], "Name": rec["name"],
            "Tasks": tasks,
            "NumWorkersRange": row(rec["range"]),
            "AttachedFiles": cell_of(rec["attached"]),
            "AutoAttachFiles": lg(rec["auto"])})

    def make_job(jtype, nv, name="createJob"):
        rng = [1, cpu_count()]
        if "numworkersrange" in nv:
            arr = num(name, nv["numworkersrange"],
                      "NumWorkersRange").ravel()
            if arr.size == 1:
                rng = [int(arr[0]), int(arr[0])]
            elif arr.size == 2:
                rng = [int(arr[0]), int(arr[1])]
            else:
                err(name, "NumWorkersRange یک یا دو عدد باشد")
            if rng[0] < 1 or rng[1] < rng[0]:
                err(name, "NumWorkersRange نامعتبر است")
        rec = {"kind": "job", "id": new_id(), "type": jtype,
               "state": "pending", "tasks": [],
               "name": text_of(nv["name"])
               if "name" in nv else "",
               "range": rng,
               "attached": texts(name, nv["attachedfiles"],
                                 "AttachedFiles")
               if "attachedfiles" in nv else [],
               "auto": bool(scalar(name,
                                   nv["autoattachfiles"],
                                   "AutoAttachFiles"))
               if "autoattachfiles" in nv else True}
        if "name" in nv and rec["name"] is None:
            err(name, "Name متن باشد")
        S["objs"][rec["id"]] = rec
        return rec

    JOB_NV = {"name", "attachedfiles", "autoattachfiles",
              "numworkersrange", "type", "profile",
              "capturediary", "pool"}

    def create_job(jtype):
        def fn(it, a):
            name = "createJob" if jtype == "independent" \
                else "createCommunicatingJob"
            pos, nv = parse_nv(name, a, JOB_NV)
            if len(pos) > 1:
                err(name, "شمار ورودی نادرست است")
            if pos and not (is_struct(pos[0])
                            and "Profile" in pos[0].fields):
                err(name, "شیء خوشه لازم است")
            return job_struct(make_job(jtype, nv, name))
        return fn

    def job_rec(name, v):
        rec = kind_of(v)
        if rec is None or rec["kind"] != "job":
            err(name, "شیء کار لازم است")
        return rec

    def add_task(it, name, job, fcn, nout, args):
        if not is_handle(fcn):
            err(name, "تابع باید function handle باشد")
        rec = {"kind": "task", "id": new_id(),
               "state": "pending", "outs": [], "error": "",
               "fcn": fcn, "nout": nout, "args": list(args),
               "fname": getattr(fcn, "name", None) or ""}
        S["objs"][rec["id"]] = rec
        job["tasks"].append(rec)
        return rec

    def create_task(it, a):
        need("createTask", a, 4)
        job = job_rec("createTask", a[0])
        if job["state"] != "pending":
            err("createTask", "کار دیگر pending نیست")
        nout = scalar("createTask", a[2], "numout", lo=0,
                      integer=True)
        items = cell_items(a[3])
        if items is None:
            err("createTask",
                "ورودی‌های وظیفه در سلول باشند")
        if items and all(isinstance(x, CellArray)
                         for x in items):
            made = [add_task(it, "createTask", job, a[1],
                             nout, cell_items(x))
                    for x in items]
            return StructArray(TASK_F, [[
                task_struct(t).data[0][0] for t in made]])
        rec = add_task(it, "createTask", job, a[1], nout,
                       items)
        return task_struct(rec)

    def run_job(it, name, job):
        if job["state"] == "cancelled":
            err(name, "کار لغو شده است")
        if job["state"] != "pending":
            err(name, "کار قبلاً فرستاده شده است")
        job["state"] = "running"
        failed = False
        for t in job["tasks"]:
            try:
                t["outs"] = call(it, name, t["fcn"],
                                 t["args"], t["nout"])
                t["state"] = "finished"
            except Exception as ex:
                t["state"] = "failed"
                t["error"] = str(ex)
                failed = True
        job["state"] = "failed" if failed else "finished"
        return job

    def submit(it, a):
        need("submit", a, 1, 1)
        job = run_job(it, "submit", job_rec("submit", a[0]))
        return job_struct(job)

    def batch(it, a):
        pos, nv = parse_nv("batch", a, JOB_NV)
        if pos and is_struct(pos[0]) \
                and "Profile" in pos[0].fields:
            pos = pos[1:]
        if len(pos) < 1:
            err("batch", "تابع لازم است")
        if text_of(pos[0]) is not None:
            err("batch",
                "صورت اسکریپتی batch در تراز نیست")
        need("batch", pos, 3, 3)
        nout = scalar("batch", pos[1], "numout", lo=0,
                      integer=True)
        items = cell_items(pos[2])
        if items is None:
            err("batch", "ورودی‌ها در سلول باشند")
        pool_n = scalar("batch", nv["pool"], "Pool", lo=0,
                        integer=True) if "pool" in nv else 0
        job = make_job("pool" if pool_n else "independent",
                       nv, "batch")
        add_task(it, "batch", job, pos[0], nout, items)
        run_job(it, "batch", job)
        return job_struct(job)

    # ---------- distributed ----------
    DIST_F = ["DistributedKind", "Data", "Codistributor",
              "GlobalSize"]
    CODIST_F = ["Dimension", "Partition", "GlobalSize"]

    def codist_struct(dim, part, gsize):
        return struct(CODIST_F, {
            "Dimension": sc(dim) if dim else empty(),
            "Partition": row(part) if part else empty(),
            "GlobalSize": row(gsize) if gsize else empty()})

    def codistributor1d(it, a):
        need("codistributor1d", a, 0, 3)
        dim = scalar("codistributor1d", a[0], "Dimension",
                     lo=1, integer=True) if a else 0
        part = []
        if len(a) >= 2:
            arr = num("codistributor1d", a[1],
                      "Partition").ravel()
            if arr.size == 0 or np.any(arr < 0) or \
                    np.any(arr != np.floor(arr)):
                err("codistributor1d",
                    "Partition بردار صحیح نامنفی باشد")
            part = [int(x) for x in arr]
        gsize = []
        if len(a) == 3:
            arr = num("codistributor1d", a[2],
                      "gsize").ravel()
            if arr.size < 2 or np.any(arr < 0):
                err("codistributor1d", "gsize نامعتبر است")
            gsize = [int(x) for x in arr]
            if dim and part and sum(part) != gsize[dim - 1]:
                err("codistributor1d",
                    "جمع Partition با gsize نمی‌خواند")
        return codist_struct(dim, part, gsize)

    def dist_wrap(kind, data, codist=None):
        arr = np.asarray(as_array(data)) \
            if not is_struct(data) else None
        gsize = list(arr.shape) if arr is not None else []
        return struct(DIST_F, {
            "DistributedKind": kind, "Data": data,
            "Codistributor": codist
            if codist is not None
            else codist_struct(0, [], gsize),
            "GlobalSize": row(gsize) if gsize else empty()})

    def check_partition(name, data, codist):
        d = codist.data[0][0]
        dim_v = np.asarray(d["Dimension"], dtype=float)
        part_v = np.asarray(d["Partition"], dtype=float)
        if dim_v.size and part_v.size:
            arr = np.asarray(as_array(data))
            dim = int(dim_v.ravel()[0])
            if dim > arr.ndim or \
                    int(part_v.sum()) != arr.shape[dim - 1]:
                err(name, "جمع Partition با اندازه نمی‌خواند")

    def distributed(it, a):
        need("distributed", a, 1, 2)
        if len(a) == 2:
            scalar("distributed", a[1], "dim", lo=1,
                   integer=True)
        return dist_wrap("distributed", a[0])

    def codistributed(it, a):
        need("codistributed", a, 1, 3)
        codist = None
        for v in a[1:]:
            if is_struct(v) and "Partition" in v.fields:
                codist = v
            else:
                scalar("codistributed", v, "workerIndex",
                       lo=1, integer=True)
        if codist is not None:
            check_partition("codistributed", a[0], codist)
        return dist_wrap("codistributed", a[0], codist)

    def is_dist(kind):
        def fn(it, a):
            need("is" + kind, a, 1, 1)
            v = a[0]
            return lg(is_struct(v)
                      and "DistributedKind" in v.fields
                      and v.data[0][0]["DistributedKind"]
                      == kind)
        return fn

    def redistribute(it, a):
        need("redistribute", a, 2, 2)
        v = a[0]
        if not (is_struct(v)
                and "DistributedKind" in v.fields):
            err("redistribute", "آرایهٔ توزیع‌شده لازم است")
        if not (is_struct(a[1])
                and "Partition" in a[1].fields):
            err("redistribute", "codistributor لازم است")
        data = v.data[0][0]["Data"]
        check_partition("redistribute", data, a[1])
        return dist_wrap(v.data[0][0]["DistributedKind"],
                         data, a[1])

    # ---------- spmd / lab (client: one worker) ----------
    def spmd_index(it, a):
        need("spmdIndex", a, 0, 0)
        return sc(1)

    def spmd_size(it, a):
        need("spmdSize", a, 0, 0)
        return sc(1)

    def barrier(it, a):
        need("spmdBarrier", a, 0, 0)
        return empty()

    def broadcast(it, a):
        need("spmdBroadcast", a, 2, 2)
        src = scalar("spmdBroadcast", a[0], "source", lo=1,
                     integer=True)
        if src != 1:
            err("spmdBroadcast",
                "روی کلاینت تنها کارگر ۱ هست")
        return a[1]

    def send(it, a):
        need("spmdSend", a, 2, 3)
        dest = num("spmdSend", a[1], "destination").ravel()
        if np.any(dest != 1):
            err("spmdSend", "روی کلاینت تنها کارگر ۱ هست")
        tag = scalar("spmdSend", a[2], "tag", lo=0,
                     integer=True) if len(a) == 3 else 0
        S["mail"].append((1, tag, a[0]))
        return empty()

    def _mail_filter(name, a):
        src, tag = None, None
        if len(a) >= 1:
            if text_of(a[0]) is not None:
                if text_of(a[0]).strip().lower() != "any":
                    err(name, "source عدد یا 'any' باشد")
            else:
                src = scalar(name, a[0], "source", lo=1,
                             integer=True)
        if len(a) == 2:
            tag = scalar(name, a[1], "tag", lo=0,
                         integer=True)
        return src, tag

    def receive(it, a):
        need("spmdReceive", a, 0, 2)
        src, tag = _mail_filter("spmdReceive", a)
        for i, (s, t, data) in enumerate(S["mail"]):
            if (src is None or s == src) and \
                    (tag is None or t == tag):
                S["mail"].pop(i)
                return multi_out(it, [data, sc(s), sc(t)])
        err("spmdReceive", "پیامی در صندوق نیست")

    def probe(it, a):
        need("spmdProbe", a, 0, 2)
        src, tag = _mail_filter("spmdProbe", a)
        hits = [(s, t) for s, t, _ in S["mail"]
                if (src is None or s == src)
                and (tag is None or t == tag)]
        return multi_out(it, [
            lg(bool(hits)),
            row([s for s, _ in hits]) if hits else empty(),
            row([t for _, t in hits]) if hits else empty()])

    def send_receive(it, a):
        need("spmdSendReceive", a, 3, 4)
        dest = scalar("spmdSendReceive", a[0],
                      "destination", lo=1, integer=True)
        if dest != 1:
            err("spmdSendReceive",
                "روی کلاینت تنها کارگر ۱ هست")
        tag = scalar("spmdSendReceive", a[3], "tag", lo=0,
                     integer=True) if len(a) == 4 else 0
        S["mail"].append((1, tag, a[1]))
        return receive(it, a[2:3] + ([sc(tag)]
                                     if len(a) == 4 else []))

    def _dest_check(name, a, idx):
        if len(a) > idx:
            v = a[idx]
            if isinstance(v, np.ndarray) and v.size == 0:
                return
            d = scalar(name, v, "destination", lo=1,
                       integer=True)
            if d != 1:
                err(name, "روی کلاینت تنها کارگر ۱ هست")

    def reduce_fn(it, a):
        need("spmdReduce", a, 2, 3)
        if not is_handle(a[0]):
            err("spmdReduce", "fcn باید handle باشد")
        _dest_check("spmdReduce", a, 2)
        return a[1]  # one worker: documented B = A

    def cat_fn(it, a):
        need("spmdCat", a, 1, 3)
        if len(a) >= 2:
            scalar("spmdCat", a[1], "dim", lo=1,
                   integer=True)
        _dest_check("spmdCat", a, 2)
        return a[0]

    def plus_fn(it, a):
        need("spmdPlus", a, 1, 2)
        _dest_check("spmdPlus", a, 1)
        return a[0]

    # ---------- misc ----------
    def tic_bytes(it, a):
        need("ticBytes", a, 0, 1)
        n = pool_rec("ticBytes", a[0])["n"] if a else \
            (S["pool"]["n"] if S["pool"] else 1)
        return struct(["NumWorkers", "Bytes"],
                      {"NumWorkers": sc(n),
                       "Bytes": np.zeros((n, 2))})

    def toc_bytes(it, a):
        need("tocBytes", a, 0, 2)
        n = S["pool"]["n"] if S["pool"] else 1
        for v in a:
            if is_struct(v) and "NumWorkers" in v.fields:
                n = int(np.asarray(
                    v.data[0][0]["NumWorkers"],
                    dtype=float).ravel()[0])
            elif is_struct(v):
                n = pool_rec("tocBytes", v)["n"]
        return np.zeros((n, 2))  # serial: nothing transferred

    def parfor_options(it, a):
        pos, nv = parse_nv(
            "parforOptions", a,
            {"maxnumworkers", "rangepartitionmethod",
             "subrangesize"})
        if len(pos) > 1:
            err("parforOptions", "شمار ورودی نادرست است")
        profile = ""
        if pos and is_struct(pos[0]):
            d = pos[0].data[0][0]
            profile = d.get("Profile", d.get("Cluster", ""))
        maxw = scalar("parforOptions", nv["maxnumworkers"],
                      "MaxNumWorkers", lo=0, integer=True) \
            if "maxnumworkers" in nv else None
        method = ""
        if "rangepartitionmethod" in nv:
            v = nv["rangepartitionmethod"]
            if text_of(v) is not None:
                method = text_of(v)
                if method not in ("auto", "fixed"):
                    err("parforOptions",
                        "RangePartitionMethod نامعتبر است")
            elif is_handle(v):
                method = "handle"
            else:
                err("parforOptions",
                    "RangePartitionMethod متن یا handle باشد")
        sub = scalar("parforOptions", nv["subrangesize"],
                     "SubrangeSize", lo=1, integer=True) \
            if "subrangesize" in nv else None
        return struct(
            ["Cluster", "MaxNumWorkers",
             "RangePartitionMethod", "SubrangeSize"],
            {"Cluster": profile,
             "MaxNumWorkers": sc(maxw) if maxw is not None
             else empty(),
             "RangePartitionMethod": method,
             "SubrangeSize": sc(sub) if sub is not None
             else empty()})

    def can_use_gpu(it, a):
        need("canUseGPU", a, 0, 0)
        return lg(False)  # no GPU behind gpuArray here

    def gpu_timeit(it, a):
        need("gputimeit", a, 1, 2)
        nout = scalar("gputimeit", a[1], "numOutputs", lo=0,
                      integer=True) if len(a) == 2 else 1
        times = []
        for _ in range(3):
            t0 = time.perf_counter()
            call(it, "gputimeit", a[0], [], nout)
            times.append(time.perf_counter() - t0)
        return sc(sorted(times)[1])

    def current_empty(it, a):
        need("getCurrentTask", a, 0, 0)
        return empty()  # documented: empty double on client

    FNS = {
        "parpool": parpool, "gcp": gcp,
        "parcluster": parcluster,
        "parfeval": parfeval,
        "parfevalOnAll": parfeval_on_all,
        "fetchOutputs": fetch_outputs,
        "fetchNext": fetch_next, "cancel": cancel,
        "afterEach": after_each, "afterAll": after_all,
        "batch": batch,
        "createJob": create_job("independent"),
        "createCommunicatingJob":
            create_job("communicating"),
        "createTask": create_task, "submit": submit,
        "distributed": distributed,
        "codistributed": codistributed,
        "codistributor1d": codistributor1d,
        "isdistributed": is_dist("distributed"),
        "iscodistributed": is_dist("codistributed"),
        "redistribute": redistribute,
        "spmdIndex": spmd_index, "spmdSize": spmd_size,
        "spmdBarrier": barrier,
        "spmdBroadcast": broadcast, "spmdSend": send,
        "spmdReceive": receive, "spmdProbe": probe,
        "spmdSendReceive": send_receive,
        "spmdReduce": reduce_fn, "spmdCat": cat_fn,
        "spmdPlus": plus_fn,
        "labindex": spmd_index, "numlabs": spmd_size,
        "labBarrier": barrier, "labBroadcast": broadcast,
        "labSend": send, "labReceive": receive,
        "labProbe": probe, "labSendReceive": send_receive,
        "gcat": cat_fn, "gop": reduce_fn, "gplus": plus_fn,
        "ticBytes": tic_bytes, "tocBytes": toc_bytes,
        "parforOptions": parfor_options,
        "canUseGPU": can_use_gpu, "gputimeit": gpu_timeit,
        "listAutoAttachedFiles": list_auto,
        "addAttachedFiles": add_attached,
        "updateAttachedFiles": update_attached,
        "deleteAttachedFiles": delete_attached,
        "getCurrentTask": current_empty,
        "getCurrentJob": current_empty,
        "getCurrentCluster": current_empty,
    }

    EX = {
        "parpool": "p = parpool(2); s = p.NumWorkers;",
        "gcp": "p = parpool(2); q = gcp('nocreate');"
               " s = q.NumWorkers;",
        "parcluster": "c = parcluster('Processes');"
                      " s = c.NumWorkers;",
        "parfeval": "f = parfeval(@(x) x.^2,1,3);"
                    " s = fetchOutputs(f);",
        "parfevalOnAll": "parpool(2);"
                         " f = parfevalOnAll(@() 7,1);"
                         " s = numel(fetchOutputs(f));",
        "fetchOutputs": "f = parfeval(@plus,1,2,3);"
                        " s = fetchOutputs(f);",
        "fetchNext": "f = parfeval(@(x) x+1,1,4);"
                     " [i,s] = fetchNext(f);",
        "cancel": "f = parfeval(@(x) x,1,5);"
                  " f = cancel(f); s = fetchOutputs(f);",
        "afterEach": "f = parfeval(@(x) [x x+1],1,3);"
                     " g = afterEach(f,@max,1);"
                     " s = fetchOutputs(g);",
        "afterAll": "f = parfeval(@(x) x,1,6);"
                    " g = afterAll(f,@(r) sum(r),1);"
                    " s = fetchOutputs(g);",
        "batch": "j = batch(@sqrt,1,{[64 100]});"
                 " r = fetchOutputs(j); s = r{1};",
        "createJob": "c = parcluster; j = createJob(c);"
                     " s = j.State;",
        "createCommunicatingJob":
            "c = parcluster;"
            " j = createCommunicatingJob(c); s = j.Type;",
        "createTask": "j = createJob(parcluster);"
                      " t = createTask(j,@plus,1,{2,3});"
                      " s = t.State;",
        "submit": "j = createJob(parcluster);"
                  " createTask(j,@plus,1,{2,3}); submit(j);"
                  " r = fetchOutputs(j); s = r{1};",
        "distributed": "d = distributed([1 2;3 4]);"
                       " s = isdistributed(d);",
        "codistributed": "d = codistributed([1 2;3 4]);"
                         " s = iscodistributed(d);",
        "codistributor1d":
            "cd = codistributor1d(1,[1,2,3,4]);"
            " s = sum(cd.Partition);",
        "isdistributed": "s = isdistributed([1 2]);",
        "iscodistributed": "s = iscodistributed([1 2]);",
        "redistribute":
            "d = codistributed([1 2;3 4]);"
            " d = redistribute(d,codistributor1d(2,[1,1]));"
            " s = d.Codistributor.Dimension;",
        "spmdIndex": "s = spmdIndex;",
        "spmdSize": "s = spmdSize;",
        "spmdBarrier": "spmdBarrier; s = spmdIndex;",
        "spmdBroadcast": "s = spmdBroadcast(1,[4 5]);",
        "spmdSend": "spmdSend([4 5],1); s = spmdReceive(1);",
        "spmdReceive": "spmdSend(9,1,3);"
                       " s = spmdReceive(1,3);",
        "spmdProbe": "spmdSend(9,1); s = spmdProbe(1);"
                     " spmdReceive(1);",
        "spmdSendReceive": "s = spmdSendReceive(1,8,1);",
        "spmdReduce": "s = spmdReduce(@plus,[1 2]);",
        "spmdCat": "s = spmdCat([1 2],2);",
        "spmdPlus": "s = spmdPlus([1 2]);",
        "labindex": "s = labindex;",
        "numlabs": "s = numlabs;",
        "labBarrier": "labBarrier; s = labindex;",
        "labBroadcast": "s = labBroadcast(1,[4 5]);",
        "labSend": "labSend([4 5],1); s = labReceive(1);",
        "labReceive": "labSend(9,1,3); s = labReceive(1,3);",
        "labProbe": "labSend(9,1); s = labProbe(1);"
                    " labReceive(1);",
        "labSendReceive": "s = labSendReceive(1,8,1);",
        "gcat": "s = gcat([1 2],2);",
        "gop": "s = gop(@plus,[1 2]);",
        "gplus": "s = gplus([1 2]);",
        "ticBytes": "parpool(2); st = ticBytes;"
                    " s = st.NumWorkers;",
        "tocBytes": "parpool(2); b = tocBytes; s = sum(b(:));",
        "parforOptions":
            "o = parforOptions(parcluster,"
            "'MaxNumWorkers',2); s = o.MaxNumWorkers;",
        "canUseGPU": "s = canUseGPU;",
        "gputimeit": "s = gputimeit(@() sum(1:10));",
        "listAutoAttachedFiles":
            "p = parpool(2); s = listAutoAttachedFiles(p);",
        "addAttachedFiles":
            "p = parpool(2);"
            " p = addAttachedFiles(p,'data.m');"
            " s = numel(p.AttachedFiles);",
        "updateAttachedFiles":
            "p = parpool(2); p = updateAttachedFiles(p);"
            " s = p.NumWorkers;",
        "deleteAttachedFiles":
            "p = parpool(2);"
            " p = addAttachedFiles(p,{'a.m','b.m'});"
            " p = deleteAttachedFiles(p,'a.m');"
            " s = numel(p.AttachedFiles);",
        "getCurrentTask": "s = isempty(getCurrentTask);",
        "getCurrentJob": "s = isempty(getCurrentJob);",
        "getCurrentCluster": "s = isempty(getCurrentCluster);",
    }
    DESC = {
        "parpool": "استخر موازی با شمار کارگر خواسته‌شده؛"
                   " اجرا در تراز سریال است.",
        "gcp": "استخر جاری؛ با 'nocreate' اگر نیست خالی.",
        "parcluster": "شیء خوشه از پروفایل Processes یا"
                      " Threads یا local.",
        "parfeval": "اجرای تابع و Future با State؛ بی‌استخر"
                    " سریال مستند است.",
        "parfevalOnAll": "اجرا روی همهٔ کارگرها؛ خروجی سلول"
                         " به‌ازای هر کارگر.",
        "fetchOutputs": "خروجی Future یا همهٔ وظیفه‌های کار"
                        " تمام‌شده.",
        "fetchNext": "نخستین خروجی خوانده‌نشده با شاخصش.",
        "cancel": "لغو Future یا کار یا وظیفهٔ در انتظار.",
        "afterEach": "فراخوان پس از هر Future.",
        "afterAll": "فراخوان پس از همهٔ Futureها با خروجی"
                    " ترکیب‌شده.",
        "batch": "کار دسته‌ای روی خوشه؛ در تراز همان‌جا"
                 " اجرا می‌شود.",
        "createJob": "کار مستقل در حالت pending.",
        "createCommunicatingJob": "کار ارتباطی در حالت"
                                  " pending.",
        "createTask": "وظیفه در کار pending؛ سلولِ سلول چند"
                      " وظیفه می‌سازد.",
        "submit": "فرستادن کار؛ در تراز سریال اجرا و finished"
                  " می‌شود.",
        "distributed": "آرایهٔ توزیع‌شده از سمت کلاینت.",
        "codistributed": "آرایهٔ هم‌توزیع میان کارگرها.",
        "codistributor1d": "طرح توزیع یک‌بعدی با Dimension و"
                           " Partition.",
        "isdistributed": "درستی برای آرایهٔ distributed.",
        "iscodistributed": "درستی برای آرایهٔ codistributed.",
        "redistribute": "بازتوزیع با codistributor تازه.",
        "spmdIndex": "شاخص کارگر جاری؛ روی کلاینت ۱.",
        "spmdSize": "شمار کارگرهای spmd؛ روی کلاینت ۱.",
        "spmdBarrier": "هم‌گام‌سازی کارگرها؛ روی کلاینت"
                       " بی‌اثر.",
        "spmdBroadcast": "پخش داده از کارگر منبع.",
        "spmdSend": "فرستادن داده به کارگر مقصد با tag"
                    " اختیاری.",
        "spmdReceive": "گرفتن دادهٔ فرستاده‌شده با منبع و"
                       " tag.",
        "spmdProbe": "آزمون رسیدن داده برای گرفتن.",
        "spmdSendReceive": "فرستادن و گرفتن هم‌زمان.",
        "spmdReduce": "کاهش آرایه‌های کارگرها با تابع دو"
                      " ورودی؛ یک کارگر یعنی خود آرایه.",
        "spmdCat": "چسباندن آرایه‌های کارگرها در بُعد داده‌شده.",
        "spmdPlus": "جمع آرایه‌های کارگرها.",
        "labindex": "نام کهنهٔ spmdIndex.",
        "numlabs": "نام کهنهٔ spmdSize.",
        "labBarrier": "نام کهنهٔ spmdBarrier.",
        "labBroadcast": "نام کهنهٔ spmdBroadcast.",
        "labSend": "نام کهنهٔ spmdSend.",
        "labReceive": "نام کهنهٔ spmdReceive.",
        "labProbe": "نام کهنهٔ spmdProbe.",
        "labSendReceive": "نام کهنهٔ spmdSendReceive.",
        "gcat": "نام کهنهٔ spmdCat.",
        "gop": "نام کهنهٔ spmdReduce.",
        "gplus": "نام کهنهٔ spmdPlus.",
        "ticBytes": "آغاز شمارش بایت میان کلاینت و کارگرها.",
        "tocBytes": "بایت منتقل‌شده از ticBytes؛ سریال صفر"
                    " است.",
        "parforOptions": "گزینه‌های parfor با MaxNumWorkers و"
                         " RangePartitionMethod.",
        "canUseGPU": "در تراز GPU نیست و false است.",
        "gputimeit": "زمان معمول اجرای تابع به ثانیه.",
        "listAutoAttachedFiles": "فایل‌های خودکار چسبیده به"
                                 " استخر یا کار.",
        "addAttachedFiles": "چسباندن فایل به استخر.",
        "updateAttachedFiles": "به‌روزکردن فایل‌های چسبیدهٔ"
                               " استخر.",
        "deleteAttachedFiles": "برداشتن فایل چسبیده از استخر.",
        "getCurrentTask": "روی کلاینت double خالی مستند است.",
        "getCurrentJob": "روی کلاینت double خالی مستند است.",
        "getCurrentCluster": "روی کلاینت double خالی مستند"
                             " است.",
    }
    ARITY = {nm: (0, 1) for nm in (
        "parpool", "gcp", "parcluster", "codistributor1d",
        "spmdIndex", "spmdSize", "spmdBarrier", "labindex",
        "numlabs", "labBarrier", "ticBytes", "tocBytes",
        "canUseGPU", "getCurrentTask", "getCurrentJob",
        "getCurrentCluster")}
    ARITY.update({"fetchOutputs": (-1, 8),
             "fetchNext": (-1, 8),
             "spmdReceive": (-1, 3), "labReceive": (-1, 3),
             "spmdProbe": (-1, 3), "labProbe": (-1, 3),
             "spmdSendReceive": (-1, 3),
             "labSendReceive": (-1, 3)})
    out = {}
    for nm, fn in FNS.items():
        help_text = f"{nm}\n{DESC[nm]}\nمثال: {EX[nm]}"
        out[nm] = (fn, help_text, ARITY.get(nm, (-1, 1)), cat)
    return out
