# -*- coding: utf-8 -*-
"""گام ۷۲۹ — سازگاری Parallel Computing Toolbox: نقص‌های
D1 تا D8 گام ۷۲۶ (fuzz726-fa.md). ثبت با glob خودکار
ext_compat* پس از ext_fuzz726؛ mr.py دست نخورد.
رجیستری گام ۷۲۶ بسته بود، پس این فایل رجیستری خودش را
دارد و ۲۸ نام آن گام را override می‌کند، به‌علاوهٔ ۱۵
نام عمومی (class و isa و isobject و properties و
methods و delete و gather و wait و diary و load و size
و numel و isempty و length و ndims) با واگذاری به
رفتار پیشین برای غیرموازی؛ جمع overrideها ۴۳ است.
۱۳ نام تازهٔ مستند (غیبت هر ۱۳ پیش از ساخت در برابر
mr.BUILTINS با جمع کل ۵۷۸۶ راستی‌آزمایی شد):
codistributor2dbc و Composite و getCodistributor و
getLocalPart و globalIndices و findJob و findTask و
demote و promote و recreate و saveProfile و
saveAsProfile و backgroundPool.
قراردادها از صفحه‌های رسمی MathWorks خوانده شد:
D1 کارگر واقعی نیست و نمی‌تواند باشد؛ استخر تازه
استخر پیشین را قطع می‌کند (Connected=false در شیء
پیشین) و شمار پیش‌فرض از CPU منطقی است نه هستهٔ
فیزیکی مستند — مانده و سنجاق دارد. D2 class نام‌های
مستند parallel.Pool و parallel.Future و
parallel.Job و parallel.Cluster و distributed و
codistributed و codistributor1d و codistributor2dbc
و Composite را می‌دهد، delete(pool/job/task) کار
می‌کند و نحو متدی p.addAttachedFiles و j.submit و
مانند آن‌ها با فیلد handle (الگوی ext_compat469)
برقرار است؛ ویژگی‌های فقط‌خواندنی با hook انتساب
نگه داشته می‌شوند. D3 gather وارون distributed و
codistributed و Composite است، حساب و مقایسه و
ترانهاده با hookهای binop/unop/transpose و
اندیس‌گذاری با hook فراخوانی struct کار می‌کند و
codistributor2dbc با LabGrid و BlockSize و
Orientation و getCodistributor و getLocalPart و
globalIndices (مثال مستند [6 6 5 5]) ساخته شد؛
فیلدهای DistributedKind و Data و GlobalSize و
Values از سند نیستند و مانده‌اند. D4 بلوک کلیدواژه‌ای
spmd نحو موتور می‌خواهد و بی‌دست‌کاری mr.py نمی‌شود؛
سنجاق ماند. D5 Future معوق است: تا fetchOutputs یا
wait اجرا نمی‌شود، پس State='queued' دیده می‌شود و
cancel پیش از اجرا اثر دارد؛ حالت running در تک‌نخی
دیده نمی‌شود و pause هنگام fetch کلاینت را می‌بندد —
مانده و سنجاق دارد. D6 شیء دست کاربر درجا به‌روز
می‌شود (submit و cancel و fetchNext و
addAttachedFiles روی همان struct می‌نشینند) و
submit و cancel خروجی برنمی‌گردانند؛ نسخهٔ کپی‌شدهٔ
قدیمی (alias) کهنه می‌ماند و سنجاق دارد. D7 اشیای
نقطه‌دار parallel.pool.DataQueue و
parallel.pool.Constant نام تخت مستند ندارند و ساخته
نشدند؛ backgroundPool تخت مستند ساخته شد (شمار
کارگر min(8, CPU منطقی)، حدس برچسب‌خورده به‌جای
هستهٔ فیزیکی). D8 findJob و findTask و promote و
demote و recreate و saveProfile و saveAsProfile
(فقط نشست جاری) و wait و diary و load برای کار
اسکریپتی batch و صورت اسکریپتی batch (فایل .m روی
دیسک، سریال) و پیش‌فرض‌های مستند parforOptions
(MaxNumWorkers=Inf و RangePartitionMethod='auto' و
AttachedFiles و AdditionalPaths خالی) و شکل مستند
tocBytes (numWorkers در ۲؛ بی‌استخر ۰ در ۲) اعمال
شد؛ زمان‌بند و انبار پایدار و پروفایل دلخواه و
تحلیل خودکار listAutoAttachedFiles و GPU واقعی
نیست و سنجاق دارد. هیچ معنای ساختگی تمام‌بسته
اعلام نشد؛ حدس‌ها در متن بالا برچسب خورده‌اند.
"""
import copy
import os
import time


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    cat = "Parallel Computing Toolbox"
    ORIG = dict(_mr.BUILTINS)
    PREV_ASSIGN = getattr(_mr, "_HANDLE_STRUCT_ASSIGN_HOOK",
                          None)
    PREV_BINOP = getattr(_mr, "_SYS_BINOP_HOOK", None)
    PREV_UNOP = getattr(_mr, "_SYS_UNOP_HOOK", None)
    PREV_TRANSPOSE = getattr(_mr, "_FIXED_TRANSPOSE_HOOK",
                             None)
    PREV_CALL = getattr(_mr, "_STRUCT_CALL_HOOK", None)

    S = {"pool": None, "bg": None, "objs": {}, "next": 1,
         "jobs": [], "profiles": {}}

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
            return np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی لازم است")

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

    def cell_of(items):
        return CellArray([list(items)]) if items \
            else CellArray([])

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
            else:
                pos.append(a[i])
                i += 1
        return pos, nv

    def cpu_count():
        try:
            return max(1, len(os.sched_getaffinity(0)))
        except Exception:
            return max(1, os.cpu_count() or 1)

    def new_id():
        i = S["next"]
        S["next"] += 1
        return i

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

    # ---------- object identity / method fields ----------
    def inject(obj, methods):
        for m in methods:
            if m not in obj.fields:
                obj.fields.append(m)
            body = ("call", m, [("var", "self729"),
                                ("cellindex",
                                 ("var", "varargin"),
                                 [("colon",)])])
            obj.data[0][0][m] = _mr.FunctionHandle(
                params=["varargin"], body=body,
                captured={"self729": obj})
        return obj

    def rec_of(v):
        if is_struct(v) and v.size == 1 and "ID" in v.fields:
            try:
                rid = int(np.asarray(
                    v.data[0][0]["ID"], dtype=float)
                    .ravel()[0])
            except Exception:
                return None
            return S["objs"].get(rid)
        return None

    def dist_kind(v):
        if is_struct(v) and v.size == 1 and \
                "DistributedKind" in v.fields:
            return v.data[0][0]["DistributedKind"]
        return None

    def is_composite(v):
        return is_struct(v) and v.size == 1 and \
            "CompositeKind" in v.fields

    def is_codist(v):
        return is_struct(v) and v.size == 1 and \
            ("Partition" in v.fields
             or "LabGrid" in v.fields) and \
            "DistributedKind" not in v.fields

    def object_class(v):
        rec = rec_of(v)
        if rec is not None:
            return {"pool": "parallel.Pool",
                    "bgpool": "parallel.BackgroundPool",
                    "cluster": "parallel.Cluster",
                    "job": "parallel.Job",
                    "task": "parallel.Task",
                    "feval": "parallel.Future",
                    "onall": "parallel.Future",
                    "aftereach": "parallel.Future",
                    "afterall": "parallel.Future"}[rec["kind"]]
        dk = dist_kind(v)
        if dk:
            return dk
        if is_composite(v):
            return "Composite"
        if is_codist(v):
            return "codistributor2dbc" \
                if "LabGrid" in v.fields \
                else "codistributor1d"
        if is_struct(v) and "RangePartitionMethod" in v.fields:
            return "parallel.ParforOptions"
        return None

    # ---------- pool / cluster ----------
    POOL_F = ["ID", "Connected", "NumWorkers", "Cluster",
              "AttachedFiles", "IdleTimeout", "SpmdEnabled",
              "AutoAddClientPath", "Busy"]
    POOL_M = ("addAttachedFiles", "updateAttachedFiles",
              "deleteAttachedFiles", "listAutoAttachedFiles",
              "delete")
    CLUSTER_F = ["ID", "Profile", "NumWorkers",
                 "NumThreads", "Modified", "Jobs"]
    CLUSTER_M = ("createJob", "createCommunicatingJob",
                 "findJob", "parpool", "batch",
                 "saveProfile", "saveAsProfile")

    def sync_pool(rec, d=None):
        d = rec["struct"].data[0][0] if d is None else d
        d.update({"ID": sc(rec["id"]),
                  "Connected": lg(rec["connected"]),
                  "NumWorkers": sc(rec["n"]),
                  "Cluster": rec["profile"],
                  "AttachedFiles": cell_of(rec["attached"]),
                  "IdleTimeout": sc(rec["idle"]),
                  "SpmdEnabled": lg(rec["spmd"]),
                  "AutoAddClientPath": lg(rec["autoadd"]),
                  "Busy": lg(False)})
        return d

    def pool_struct(rec):
        obj = StructArray(list(POOL_F), [[{}]])
        rec["struct"] = obj
        sync_pool(rec)
        return inject(obj, POOL_M)

    def make_pool(profile, n, attached, idle=30, spmd=True,
                  autoadd=True):
        old = S["pool"]
        if old is not None and old["connected"]:
            old["connected"] = False
            if old.get("struct") is not None:
                sync_pool(old)
        rec = {"kind": "pool", "id": new_id(), "n": n,
               "profile": profile, "attached": list(attached),
               "idle": idle, "spmd": spmd, "autoadd": autoadd,
               "connected": True, "struct": None}
        S["objs"][rec["id"]] = rec
        S["pool"] = rec
        return pool_struct(rec)

    def pool_rec(name, v):
        rec = rec_of(v)
        if rec is None or rec["kind"] not in ("pool",
                                              "bgpool"):
            err(name, "استخر موازی لازم است")
        rec["struct"] = v
        return rec

    def cluster_jobs(profile):
        return [j for j in S["jobs"]
                if j["profile"] == profile
                and not j.get("deleted")]

    def sync_cluster(rec, d=None):
        d = rec["struct"].data[0][0] if d is None else d
        jobs = cluster_jobs(rec["profile"])
        d.update({"ID": sc(rec["id"]),
                  "Profile": rec["profile"],
                  "NumWorkers": sc(rec["nworkers"]),
                  "NumThreads": sc(rec["nthreads"]),
                  "Modified": lg(rec["modified"]),
                  "Jobs": job_array(jobs)
                  if jobs else CellArray([])})
        return d

    def cluster_struct(rec):
        obj = StructArray(list(CLUSTER_F), [[{}]])
        rec["struct"] = obj
        sync_cluster(rec)
        return inject(obj, CLUSTER_M)

    def make_cluster(profile):
        saved = S["profiles"].get(profile, {})
        rec = {"kind": "cluster", "id": new_id(),
               "profile": profile,
               "nworkers": saved.get("NumWorkers",
                                     cpu_count()),
               "nthreads": saved.get("NumThreads", 1),
               "modified": False, "struct": None}
        S["objs"][rec["id"]] = rec
        return cluster_struct(rec)

    def parcluster(it, a):
        need("parcluster", a, 0, 1)
        profile = "Processes"
        if a:
            t = text_of(a[0])
            if t is None:
                err("parcluster", "نام پروفایل متن باشد")
            profile = t
        if profile not in ("Processes", "Threads", "local") \
                and profile not in S["profiles"]:
            err("parcluster",
                f"پروفایل '{profile}' در تراز نیست")
        return make_cluster(profile)

    def cluster_rec(name, v):
        rec = rec_of(v)
        if rec is None or rec["kind"] != "cluster":
            err(name, "شیء خوشه لازم است")
        rec["struct"] = v
        return rec

    def parpool(it, a):
        # method form c.parpool(...) arrives as parpool(c,...)
        cluster = None
        if a and rec_of(a[0]) is not None and \
                rec_of(a[0])["kind"] == "cluster":
            cluster = cluster_rec("parpool", a[0])
            a = a[1:]
        pos, nv = parse_nv("parpool", a,
                           {"attachedfiles", "idletimeout",
                            "spmdenabled",
                            "autoaddclientpath"})
        profile = cluster["profile"] if cluster \
            else "Processes"
        n = None
        for v in pos:
            t = text_of(v)
            if t is not None:
                if t not in ("Processes", "Threads",
                              "local") \
                        and t not in S["profiles"]:
                    err("parpool",
                        f"پروفایل '{t}' در تراز نیست")
                profile = t
            elif is_struct(v) and "Profile" in v.fields:
                profile = cluster_rec("parpool", v)["profile"]
            else:
                arr = num("parpool", v, "poolsize").ravel()
                if arr.size == 1:
                    n = scalar("parpool", v, "poolsize",
                               lo=1, integer=True)
                elif arr.size == 2 and np.all(
                        arr == np.floor(arr)) \
                        and 1 <= arr[0] <= arr[1]:
                    n = int(arr[1])
                else:
                    err("parpool",
                        "poolsize عدد صحیح مثبت یا بازه باشد")
        if n is None:
            n = cluster["nworkers"] if cluster \
                else S["profiles"].get(profile, {}).get(
                    "NumWorkers", cpu_count())
        attached = texts("parpool", nv["attachedfiles"],
                         "AttachedFiles") \
            if "attachedfiles" in nv else []
        idle = scalar("parpool", nv["idletimeout"],
                      "IdleTimeout", lo=0) \
            if "idletimeout" in nv else 30
        if "idletimeout" in nv and idle != int(idle):
            err("parpool", "IdleTimeout عدد صحیح باشد")
        spmd = bool(scalar("parpool", nv["spmdenabled"],
                           "SpmdEnabled")) \
            if "spmdenabled" in nv else True
        autoadd = bool(scalar("parpool",
                              nv["autoaddclientpath"],
                              "AutoAddClientPath")) \
            if "autoaddclientpath" in nv else True
        return make_pool(profile, n, attached, idle, spmd,
                         autoadd)

    def gcp(it, a):
        need("gcp", a, 0, 1)
        if a:
            t = text_of(a[0])
            if t is None or t.strip().lower() != "nocreate":
                err("gcp", "تنها گزینهٔ مستند 'nocreate' است")
            if S["pool"] is None or \
                    not S["pool"]["connected"]:
                return empty()
            return pool_struct(S["pool"])
        if S["pool"] is None or not S["pool"]["connected"]:
            return make_pool("Processes", cpu_count(), [])
        return pool_struct(S["pool"])

    def background_pool(it, a):
        need("backgroundPool", a, 0, 0)
        if S["bg"] is None:
            rec = {"kind": "bgpool", "id": new_id(),
                   "n": min(8, cpu_count()),
                   "profile": "Threads", "attached": [],
                   "idle": 30, "spmd": False, "autoadd": True,
                   "connected": True, "struct": None}
            S["objs"][rec["id"]] = rec
            S["bg"] = rec
        return pool_struct(S["bg"])

    def add_attached(it, a):
        need("addAttachedFiles", a, 2, 2)
        rec = pool_rec("addAttachedFiles", a[0])
        for f in texts("addAttachedFiles", a[1], "files"):
            if f not in rec["attached"]:
                rec["attached"].append(f)
        sync_pool(rec)
        return a[0]

    def update_attached(it, a):
        need("updateAttachedFiles", a, 1, 1)
        rec = pool_rec("updateAttachedFiles", a[0])
        sync_pool(rec)
        return a[0]

    def delete_attached(it, a):
        need("deleteAttachedFiles", a, 2, 2)
        rec = pool_rec("deleteAttachedFiles", a[0])
        drop = texts("deleteAttachedFiles", a[1], "files")
        rec["attached"] = [f for f in rec["attached"]
                           if f not in drop]
        sync_pool(rec)
        return a[0]

    def list_auto(it, a):
        need("listAutoAttachedFiles", a, 1, 1)
        if rec_of(a[0]) is None:
            err("listAutoAttachedFiles",
                "استخر یا کار یا وظیفه لازم است")
        return CellArray([])  # no auto-attach analysis

    def save_profile(it, a):
        need("saveProfile", a, 1, 1)
        rec = cluster_rec("saveProfile", a[0])
        S["profiles"][rec["profile"]] = {
            "NumWorkers": rec["nworkers"],
            "NumThreads": rec["nthreads"]}
        rec["modified"] = False
        sync_cluster(rec)
        return empty()

    def save_as_profile(it, a):
        need("saveAsProfile", a, 2, 2)
        rec = cluster_rec("saveAsProfile", a[0])
        t = text_of(a[1])
        if t is None or not t.strip():
            err("saveAsProfile", "نام پروفایل متن باشد")
        rec["profile"] = t.strip()
        S["profiles"][rec["profile"]] = {
            "NumWorkers": rec["nworkers"],
            "NumThreads": rec["nthreads"]}
        rec["modified"] = False
        sync_cluster(rec)
        return empty()

    # ---------- futures (deferred serial) ----------
    FUT_F = ["ID", "State", "Read", "OutputArguments",
             "Error"]
    FUT_M = ("cancel", "fetchOutputs", "wait", "afterEach",
             "afterAll")

    def sync_future(rec, d=None):
        if d is None:
            if rec.get("struct") is None:
                return
            d = rec["struct"].data[0][0]
        out_cell = rec.get("out_cell")
        if out_cell is None:
            out_cell = cell_of(rec["outs"]) \
                if rec["state"] == "finished" \
                else CellArray([])
        d.update({"ID": sc(rec["id"]), "State": rec["state"],
                  "Read": lg(rec["read"]),
                  "OutputArguments": out_cell,
                  "Error": rec["error"]})
        return d

    def future_struct(rec):
        obj = StructArray(list(FUT_F), [[{}]])
        rec["struct"] = obj
        sync_future(rec)
        return inject(obj, FUT_M)

    def make_future(name, fcn, nout, args, kind="feval",
                    workers=1, parents=None):
        if not is_handle(fcn):
            err(name, "تابع باید function handle باشد")
        rec = {"kind": kind, "id": new_id(),
               "state": "queued", "read": False, "outs": [],
               "error": "", "nout": nout, "fcn": fcn,
               "args": list(args), "workers": workers,
               "parents": parents or [], "struct": None,
               "out_cell": None}
        S["objs"][rec["id"]] = rec
        return rec

    def ensure_future(it, name, rec):
        if rec["state"] != "queued":
            return rec
        rec["state"] = "running"
        sync_future(rec)
        try:
            args = rec["args"]
            if rec["kind"] == "aftereach":
                parent = rec["parents"][0]
                ensure_future(it, name, parent)
                if parent["state"] != "finished":
                    raise EvalError(
                        f"Future والد {parent['state']} است")
                args = parent["outs"]
            elif rec["kind"] == "afterall":
                firsts = []
                for parent in rec["parents"]:
                    ensure_future(it, name, parent)
                    if parent["state"] != "finished":
                        raise EvalError(
                            f"Future والد {parent['state']} است")
                    firsts.append(parent["outs"][0]
                                  if parent["outs"]
                                  else empty())
                if len(firsts) == 1:
                    combined = firsts[0]
                elif firsts and all(
                        isinstance(x, np.ndarray)
                        and x.size == 1 for x in firsts):
                    combined = row(
                        [float(np.asarray(x).ravel()[0])
                         for x in firsts])
                else:
                    combined = cell_of(firsts)
                args = [combined]
            if rec["kind"] == "onall":
                per = [call(it, name, rec["fcn"], args,
                            rec["nout"])
                       for _ in range(rec["workers"])]
                rec["outs"] = per
                rec["out_cell"] = cell_of(
                    [cell_of(o) for o in per])
            else:
                rec["outs"] = call(it, name, rec["fcn"],
                                   args, rec["nout"])
                rec["out_cell"] = cell_of(rec["outs"])
            rec["state"] = "finished"
        except Exception as ex:
            rec["state"] = "failed"
            rec["error"] = str(ex)
            rec["out_cell"] = CellArray([])
        sync_future(rec)
        return rec

    def split_pool_arg(name, a):
        if a and (is_struct(a[0]) or
                  (isinstance(a[0], np.ndarray)
                   and a[0].size == 0)):
            workers = None
            if is_struct(a[0]):
                rec = pool_rec(name, a[0])
                if not rec["connected"]:
                    err(name, "استخر قطع است")
                workers = rec["n"]
            return a[1:], workers
        return a, None

    def parfeval(it, a):
        a, _ = split_pool_arg("parfeval", a)
        need("parfeval", a, 2)
        nout = scalar("parfeval", a[1], "numout", lo=0,
                      integer=True)
        return future_struct(
            make_future("parfeval", a[0], nout, a[2:]))

    def parfeval_on_all(it, a):
        a, workers = split_pool_arg("parfevalOnAll", a)
        need("parfevalOnAll", a, 2)
        nout = scalar("parfevalOnAll", a[1], "numout", lo=0,
                      integer=True)
        if workers is None:
            workers = S["pool"]["n"] \
                if S["pool"] and S["pool"]["connected"] \
                else 1
        return future_struct(make_future(
            "parfevalOnAll", a[0], nout, a[2:],
            kind="onall", workers=workers))

    def future_recs(name, v):
        if not is_struct(v) or "State" not in v.fields:
            err(name, "Future لازم است")
        recs = []
        for i in range(v.shape[0]):
            for j in range(v.shape[1]):
                d = v.data[i][j]
                rec = S["objs"].get(
                    int(np.asarray(d["ID"], dtype=float)
                        .ravel()[0]))
                if rec is None or rec["kind"] not in (
                        "feval", "onall", "aftereach",
                        "afterall"):
                    err(name, "Future لازم است")
                rec["elem"] = d
                recs.append(rec)
        return recs

    def fetch_outputs(it, a):
        need("fetchOutputs", a, 1, 1)
        rec = rec_of(a[0])
        if rec is not None and rec["kind"] == "job":
            rec["struct"] = a[0]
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
        for r in recs:
            ensure_future(it, "fetchOutputs", r)
        if len(recs) > 1:
            for r in recs:
                r["read"] = True
                sync_future(r, r.get("elem"))
            return cell_of([cell_of(r["outs"])
                            if r["kind"] != "onall"
                            else r["out_cell"]
                            for r in recs])
        r = recs[0]
        if r["state"] == "failed":
            err("fetchOutputs",
                f"Future خطا داد: {r['error']}")
        if r["state"] == "cancelled":
            err("fetchOutputs", "Future لغو شده است")
        r["read"] = True
        sync_future(r, r.get("elem"))
        if r["kind"] == "onall":
            return r["out_cell"]
        return multi_out(it, list(r["outs"]) or [empty()])

    def fetch_next(it, a):
        need("fetchNext", a, 1, 2)
        recs = future_recs("fetchNext", a[0])
        for idx, r in enumerate(recs, start=1):
            if not r["read"] and r["state"] != "cancelled":
                ensure_future(it, "fetchNext", r)
                if r["state"] == "failed":
                    err("fetchNext",
                        f"Future خطا داد: {r['error']}")
                r["read"] = True
                sync_future(r, r.get("elem"))
                return multi_out(it, [sc(idx)]
                                 + list(r["outs"]))
        err("fetchNext", "خروجی خوانده‌نشده‌ای نیست")

    def cancel(it, a):
        need("cancel", a, 1, 1)
        v = a[0]
        if is_struct(v) and "State" in v.fields \
                and v.size > 1:
            for r in future_recs("cancel", v):
                if r["state"] in ("queued", "running"):
                    r["state"] = "cancelled"
                    sync_future(r, r.get("elem"))
            return empty()
        rec = rec_of(v)
        if rec is None:
            err("cancel", "Future یا کار یا وظیفه لازم است")
        rec["struct"] = v
        if rec["state"] in ("pending", "queued", "running"):
            rec["state"] = "cancelled"
        if rec["kind"] in ("feval", "onall", "aftereach",
                           "afterall"):
            sync_future(rec)
        elif rec["kind"] == "job":
            for t in rec["tasks"]:
                if t["state"] == "pending":
                    t["state"] = "cancelled"
            sync_job(rec)
        elif rec["kind"] == "task":
            sync_task(rec)
        return empty()

    def after_each(it, a):
        # future form; DataQueue form is dotted (D7 pin)
        if len(a) == 2 and is_handle(a[1]):
            err("afterEach",
                "parallel.pool.DataQueue در تراز نیست")
        need("afterEach", a, 3, 3)
        recs = future_recs("afterEach", a[0])
        nout = scalar("afterEach", a[2], "numout", lo=0,
                      integer=True)
        made = [make_future("afterEach", a[1], nout, [],
                            kind="aftereach", parents=[r])
                for r in recs]
        if len(made) == 1:
            return future_struct(made[0])
        return StructArray(list(FUT_F) + list(FUT_M),
                           [[future_struct(r).data[0][0]
                             for r in made]])

    def after_all(it, a):
        need("afterAll", a, 3, 3)
        recs = future_recs("afterAll", a[0])
        nout = scalar("afterAll", a[2], "numout", lo=0,
                      integer=True)
        rec = make_future("afterAll", a[1], nout, [],
                          kind="afterall", parents=recs)
        return future_struct(rec)

    # ---------- jobs / tasks ----------
    JOB_F = ["ID", "Type", "State", "Name", "Tasks",
             "NumWorkersRange", "AttachedFiles",
             "AutoAttachFiles"]
    JOB_M = ("submit", "cancel", "delete", "fetchOutputs",
             "wait", "diary", "load", "createTask",
             "findTask", "recreate")
    TASK_F = ["ID", "State", "Function", "OutputArguments",
              "Error", "Diary"]
    TASK_M = ("cancel", "delete", "fetchOutputs")

    def sync_task(rec, d=None):
        if d is None:
            if rec.get("struct") is None:
                return
            d = rec["struct"].data[0][0]
        d.update({"ID": sc(rec["id"]), "State": rec["state"],
                  "Function": rec["fname"],
                  "OutputArguments": cell_of(rec["outs"]),
                  "Error": rec["error"],
                  "Diary": rec.get("diary", "")})
        return d

    def task_struct(rec):
        obj = StructArray(list(TASK_F), [[{}]])
        rec["struct"] = obj
        sync_task(rec)
        return inject(obj, TASK_M)

    def task_array(tasks):
        if not tasks:
            return CellArray([])
        return StructArray(
            list(TASK_F) + list(TASK_M),
            [[task_struct(t).data[0][0] for t in tasks]])

    def sync_job(rec, d=None):
        if d is None:
            if rec.get("struct") is None:
                return
            d = rec["struct"].data[0][0]
        d.update({"ID": sc(rec["id"]), "Type": rec["type"],
                  "State": rec["state"], "Name": rec["name"],
                  "Tasks": task_array(rec["tasks"]),
                  "NumWorkersRange": row(rec["range"]),
                  "AttachedFiles": cell_of(rec["attached"]),
                  "AutoAttachFiles": lg(rec["auto"])})
        return d

    def job_struct(rec):
        obj = StructArray(list(JOB_F), [[{}]])
        rec["struct"] = obj
        sync_job(rec)
        return inject(obj, JOB_M)

    def job_array(jobs):
        if not jobs:
            return CellArray([])
        return StructArray(
            list(JOB_F) + list(JOB_M),
            [[job_struct(j).data[0][0] for j in jobs]])

    def make_job(jtype, nv, profile, name="createJob"):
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
               "range": rng, "profile": profile,
               "attached": texts(name, nv["attachedfiles"],
                                 "AttachedFiles")
               if "attachedfiles" in nv else [],
               "auto": bool(scalar(name,
                                   nv["autoattachfiles"],
                                   "AutoAttachFiles"))
               if "autoattachfiles" in nv else True,
               "vars": None, "script": None, "diary": "",
               "deleted": False, "struct": None}
        if "name" in nv and rec["name"] is None:
            err(name, "Name متن باشد")
        S["objs"][rec["id"]] = rec
        S["jobs"].append(rec)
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
            profile = "Processes"
            if pos:
                profile = cluster_rec(name, pos[0])["profile"]
            if "profile" in nv:
                t = text_of(nv["profile"])
                if t is None:
                    err(name, "Profile متن باشد")
                profile = t
            return job_struct(make_job(jtype, nv, profile,
                                       name))
        return fn

    def job_rec(name, v):
        rec = rec_of(v)
        if rec is None or rec["kind"] != "job":
            err(name, "شیء کار لازم است")
        rec["struct"] = v
        return rec

    def add_task(name, job, fcn, nout, args):
        if not is_handle(fcn):
            err(name, "تابع باید function handle باشد")
        rec = {"kind": "task", "id": new_id(),
               "state": "pending", "outs": [], "error": "",
               "fcn": fcn, "nout": nout, "args": list(args),
               "fname": getattr(fcn, "name", None) or "",
               "diary": "", "job": job, "struct": None}
        S["objs"][rec["id"]] = rec
        job["tasks"].append(rec)
        sync_job(job)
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
            err("createTask", "ورودی‌های وظیفه در سلول باشند")
        if items and all(isinstance(x, CellArray)
                         for x in items):
            made = [add_task("createTask", job, a[1], nout,
                             cell_items(x)) for x in items]
            return task_array(made)
        return task_struct(
            add_task("createTask", job, a[1], nout, items))

    def run_job(it, name, job):
        if job["state"] == "cancelled":
            err(name, "کار لغو شده است")
        if job["state"] != "pending":
            err(name, "کار قبلاً فرستاده شده است")
        job["state"] = "running"
        sync_job(job)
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
            sync_task(t)
        job["state"] = "failed" if failed else "finished"
        sync_job(job)
        return job

    def submit(it, a):
        need("submit", a, 1, 1)
        run_job(it, "submit", job_rec("submit", a[0]))
        return empty()

    def batch(it, a):
        cluster = None
        if a and rec_of(a[0]) is not None and \
                rec_of(a[0])["kind"] == "cluster":
            cluster = cluster_rec("batch", a[0])
            a = a[1:]
        pos, nv = parse_nv("batch", a, JOB_NV)
        profile = cluster["profile"] if cluster \
            else "Processes"
        if "profile" in nv:
            profile = text_of(nv["profile"]) or profile
        if pos and is_struct(pos[0]) \
                and "Profile" in pos[0].fields:
            profile = cluster_rec("batch", pos[0])["profile"]
            pos = pos[1:]
        if len(pos) < 1:
            err("batch", "تابع یا اسکریپت لازم است")
        if text_of(pos[0]) is not None:
            # documented script form, serial on this machine
            script = text_of(pos[0]).strip()
            path = script if script.endswith(".m") \
                else script + ".m"
            if not os.path.isfile(path):
                err("batch", f"اسکریپت '{script}' پیدا نشد")
            job = make_job("independent", nv, profile,
                           "batch")
            job["script"] = script
            job["state"] = "running"
            try:
                with open(path, encoding="utf-8") as fh:
                    src = fh.read()
                job["vars"] = dict(
                    _mr.run_source(src).env)
                job["state"] = "finished"
            except Exception as ex:
                job["state"] = "failed"
                job["diary"] = str(ex)
            return job_struct(job)
        need("batch", pos, 3, 3)
        nout = scalar("batch", pos[1], "numout", lo=0,
                      integer=True)
        items = cell_items(pos[2])
        if items is None:
            err("batch", "ورودی‌ها در سلول باشند")
        pool_n = scalar("batch", nv["pool"], "Pool", lo=0,
                        integer=True) if "pool" in nv else 0
        job = make_job("pool" if pool_n else "independent",
                       nv, profile, "batch")
        add_task("batch", job, pos[0], nout, items)
        run_job(it, "batch", job)
        return job_struct(job)

    def find_job(it, a):
        need("findJob", a, 1)
        rec = cluster_rec("findJob", a[0])
        jobs = cluster_jobs(rec["profile"])
        # name-value filter subset: 'Name', value
        pos, nv = parse_nv("findJob", a[1:], {"name",
                                              "state"})
        if "name" in nv:
            want = text_of(nv["name"])
            jobs = [j for j in jobs if j["name"] == want]
        if "state" in nv:
            want = text_of(nv["state"])
            jobs = [j for j in jobs if j["state"] == want]
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested >= 4:
            groups = [[j for j in jobs
                       if j["state"] == st]
                      for st in ("pending", "queued",
                                 "running", "finished")]
            # failed jobs join finished group (documented
            # four-way split has no failed bucket)
            groups[3] += [j for j in jobs
                          if j["state"] == "failed"]
            return multi_out(it, [job_array(g)
                                  for g in groups])
        return job_array(jobs)

    def find_task(it, a):
        need("findTask", a, 1, 3)
        job = job_rec("findTask", a[0])
        tasks = list(job["tasks"])
        if len(a) >= 2 and is_handle(a[1]):
            want = getattr(a[1], "name", None)
            tasks = [t for t in tasks
                     if t["fname"] == want]
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested >= 3:
            groups = [[t for t in tasks
                       if t["state"] == "pending"],
                      [t for t in tasks
                       if t["state"] == "running"],
                      [t for t in tasks
                       if t["state"] in ("finished",
                                         "failed")]]
            return multi_out(it, [task_array(g)
                                  for g in groups])
        return task_array(tasks)

    def queue_move(name, a, delta):
        need(name, a, 1, 2)
        v = a[-1]
        job = job_rec(name, v)
        pending = [j for j in S["jobs"]
                   if j["state"] == "pending"
                   and not j.get("deleted")]
        if job not in pending:
            err(name, "کار در صف pending نیست")
        i = pending.index(job)
        j = i + delta
        if 0 <= j < len(pending):
            other = pending[j]
            ia, ib = S["jobs"].index(job), \
                S["jobs"].index(other)
            S["jobs"][ia], S["jobs"][ib] = \
                S["jobs"][ib], S["jobs"][ia]
        return empty()

    def promote(it, a):
        return queue_move("promote", a, -1)

    def demote(it, a):
        return queue_move("demote", a, 1)

    def recreate(it, a):
        need("recreate", a, 1, 1)
        old = job_rec("recreate", a[0])
        nv = {"name": old["name"]} if old["name"] else {}
        job = make_job(old["type"], nv, old["profile"],
                       "recreate")
        job["attached"] = list(old["attached"])
        job["range"] = list(old["range"])
        job["auto"] = old["auto"]
        for t in old["tasks"]:
            add_task("recreate", job, t["fcn"], t["nout"],
                     list(t["args"]))
        return job_struct(job)

    def wait729(it, a):
        if a and rec_of(a[0]) is not None:
            rec = rec_of(a[0])
            rec["struct"] = a[0]
            state = text_of(a[1]) if len(a) >= 2 else None
            timeout = scalar("wait", a[2], "timeout", lo=0) \
                if len(a) >= 3 else None
            if rec["kind"] in ("feval", "onall",
                               "aftereach", "afterall"):
                if state is not None and state not in (
                        "queued", "running", "finished",
                        "failed", "cancelled"):
                    err("wait", f"حالت '{state}' مستند نیست")
                if rec["state"] == "queued" and \
                        state != "queued":
                    ensure_future(it, "wait", rec)
                ok = state is None or rec["state"] == state \
                    or (state == "finished"
                        and rec["state"] == "failed")
                return lg(bool(ok))
            if rec["kind"] == "job":
                if state is not None and state not in (
                        "pending", "queued", "running",
                        "finished", "failed"):
                    err("wait", f"حالت '{state}' مستند نیست")
                want = state or "finished"
                if rec["state"] == want or \
                        (want == "finished"
                         and rec["state"] == "failed"):
                    return lg(True)
                if timeout is not None:
                    return lg(False)
                err("wait",
                    "کار به حالت خواسته نمی‌رسد؛ "
                    "زمان‌بند واقعی نیست")
        return ORIG["wait"](it, a)

    def diary729(it, a):
        if a and rec_of(a[0]) is not None and \
                rec_of(a[0])["kind"] == "job":
            rec = job_rec("diary", a[0])
            text = rec.get("diary", "") or "\n".join(
                t.get("diary", "") for t in rec["tasks"])
            if len(a) >= 2:
                fname = text_of(a[1])
                if fname is None:
                    err("diary", "نام فایل متن باشد")
                with open(fname, "w", encoding="utf-8") as fh:
                    fh.write(text)
            return empty()
        return ORIG["diary"](it, a)

    def load729(it, a):
        if a and rec_of(a[0]) is not None and \
                rec_of(a[0])["kind"] == "job":
            rec = job_rec("load", a[0])
            if rec["state"] != "finished":
                err("load", "کار در حالت 'finished' نیست")
            if rec["vars"] is None:
                err("load",
                    "load فقط برای کار اسکریپتی batch است")
            names = [text_of(x) for x in a[1:]]
            for k, v in rec["vars"].items():
                if not names or k in names:
                    it.env[k] = copy.deepcopy(v)
            return empty()
        return ORIG["load"](it, a)

    def delete729(it, a):
        if len(a) == 1:
            rec = rec_of(a[0])
            if rec is not None:
                rec["struct"] = a[0]
                if rec["kind"] in ("pool", "bgpool"):
                    rec["connected"] = False
                    if S["pool"] is rec:
                        S["pool"] = None
                    if S["bg"] is rec:
                        S["bg"] = None
                    sync_pool(rec)
                    return empty()
                if rec["kind"] == "job":
                    rec["deleted"] = True
                    if rec in S["jobs"]:
                        S["jobs"].remove(rec)
                    return empty()
                if rec["kind"] == "task":
                    job = rec.get("job")
                    if job and rec in job["tasks"]:
                        job["tasks"].remove(rec)
                        sync_job(job)
                    return empty()
                if rec["kind"] in ("feval", "onall",
                                   "aftereach", "afterall"):
                    if rec["state"] == "queued":
                        rec["state"] = "cancelled"
                        sync_future(rec)
                    return empty()
            if is_struct(a[0]) and a[0].size == 0:
                return empty()
            if isinstance(a[0], np.ndarray) and a[0].size == 0:
                return empty()
        return ORIG["delete"](it, a)

    # ---------- distributed / codistributed ----------
    DIST_M = ("gather", "getCodistributor", "getLocalPart",
              "globalIndices")

    def codist1_struct(dim, part, gsize):
        obj = StructArray(
            ["Dimension", "Partition", "GlobalSize"], [[{
                "Dimension": sc(dim) if dim else empty(),
                "Partition": row(part) if part else empty(),
                "GlobalSize": row(gsize) if gsize
                else empty()}]])
        return inject(obj, ("globalIndices",))

    def codist2_struct(grid, block, orient="row",
                       gsize=None):
        obj = StructArray(
            ["LabGrid", "BlockSize", "Orientation",
             "GlobalSize"], [[{
                 "LabGrid": row(grid),
                 "BlockSize": sc(block),
                 "Orientation": orient,
                 "GlobalSize": row(gsize) if gsize
                 else empty()}]])
        return inject(obj, ("globalIndices",))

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
        return codist1_struct(dim, part, gsize)

    def codistributor2dbc(it, a):
        need("codistributor2dbc", a, 0, 3)
        grid, block, orient = [1, 1], 1, "row"
        if a:
            arr = num("codistributor2dbc", a[0],
                      "labGrid").ravel()
            if arr.size != 2 or np.any(arr < 1) or \
                    np.any(arr != np.floor(arr)):
                err("codistributor2dbc",
                    "labGrid بردار صحیح مثبت ۲تایی باشد")
            grid = [int(x) for x in arr]
        if len(a) >= 2:
            block = scalar("codistributor2dbc", a[1],
                           "blockSize", lo=1, integer=True)
        if len(a) == 3:
            t = text_of(a[2])
            if t is None or t.strip() not in ("row", "col"):
                err("codistributor2dbc",
                    "orientation یکی از 'row' و 'col' باشد")
            orient = t.strip()
        return codist2_struct(grid, block, orient)

    def dist_wrap(kind, data, codist=None):
        arr = None
        if not is_struct(data) and \
                not isinstance(data, CellArray):
            try:
                arr = np.asarray(as_array(data))
            except Exception:
                arr = None
        gsize = list(arr.shape) if arr is not None else []
        if codist is None:
            codist = codist1_struct(0, [], gsize)
        obj = StructArray(
            ["DistributedKind", "Data", "Codistributor",
             "GlobalSize"], [[{
                 "DistributedKind": kind, "Data": data,
                 "Codistributor": codist,
                 "GlobalSize": row(gsize) if gsize
                 else empty()}]])
        return inject(obj, DIST_M)

    def check_partition(name, data, codist):
        d = codist.data[0][0]
        if "Partition" not in d:
            return
        dim_v = np.asarray(d["Dimension"], dtype=float)
        part_v = np.asarray(d["Partition"], dtype=float)
        if dim_v.size and part_v.size:
            arr = np.asarray(as_array(data))
            dim = int(dim_v.ravel()[0])
            if dim > arr.ndim or \
                    int(part_v.sum()) != arr.shape[dim - 1]:
                err(name, "جمع Partition با اندازه نمی‌خواند")

    def unwrap_dist(v):
        return v.data[0][0]["Data"]

    def distributed(it, a):
        need("distributed", a, 1, 2)
        data = unwrap_dist(a[0]) if dist_kind(a[0]) else a[0]
        if len(a) == 2:
            if is_codist(a[1]):
                check_partition("distributed", data, a[1])
                return dist_wrap("distributed", data, a[1])
            scalar("distributed", a[1], "dim", lo=1,
                   integer=True)
        return dist_wrap("distributed", data)

    def codistributed(it, a):
        need("codistributed", a, 1, 3)
        data = unwrap_dist(a[0]) if dist_kind(a[0]) else a[0]
        codist = None
        for v in a[1:]:
            if is_codist(v):
                codist = v
            else:
                scalar("codistributed", v, "workerIndex",
                       lo=1, integer=True)
        if codist is not None:
            check_partition("codistributed", data, codist)
        return dist_wrap("codistributed", data, codist)

    def is_dist(kind):
        def fn(it, a):
            need("is" + kind, a, 1, 1)
            return lg(dist_kind(a[0]) == kind)
        return fn

    def redistribute(it, a):
        need("redistribute", a, 2, 2)
        if not dist_kind(a[0]):
            err("redistribute", "آرایهٔ توزیع‌شده لازم است")
        if not is_codist(a[1]):
            err("redistribute", "codistributor لازم است")
        data = unwrap_dist(a[0])
        check_partition("redistribute", data, a[1])
        return dist_wrap(dist_kind(a[0]), data, a[1])

    def get_codistributor(it, a):
        need("getCodistributor", a, 1, 1)
        if not dist_kind(a[0]):
            err("getCodistributor",
                "آرایهٔ توزیع‌شده لازم است")
        return a[0].data[0][0]["Codistributor"]

    def local_indices(codist, shape, dim, lab=1):
        """1-based global indices of lab's local part."""
        d = codist.data[0][0]
        if "Partition" in d:
            dim_v = np.asarray(d["Dimension"], dtype=float)
            part_v = np.asarray(d["Partition"], dtype=float)
            cdim = int(dim_v.ravel()[0]) if dim_v.size \
                else (2 if len(shape) > 1 and shape[1] > 1
                      else 1)
            if dim != cdim:
                return list(range(1, shape[dim - 1] + 1))
            if part_v.size:
                part = [int(x) for x in part_v.ravel()]
            else:
                n = shape[dim - 1]
                part = [n]
            if lab < 1 or lab > len(part):
                err("globalIndices", "lab بیرون از Partition")
            start = sum(part[:lab - 1]) + 1
            return list(range(start, start + part[lab - 1]))
        grid = [int(x) for x in
                np.asarray(d["LabGrid"], dtype=float).ravel()]
        block = int(np.asarray(d["BlockSize"], dtype=float)
                    .ravel()[0])
        orient = d.get("Orientation", "row")
        # lab numbering: row-major (row) / column-major (col)
        if orient == "col":
            lab_r = (lab - 1) % grid[0]
            lab_c = (lab - 1) // grid[0]
        else:
            lab_r = (lab - 1) // grid[1]
            lab_c = (lab - 1) % grid[1]
        slot = lab_r if dim == 1 else lab_c
        nslot = grid[0] if dim == 1 else grid[1]
        idx = []
        base = slot * block
        while base < shape[dim - 1]:
            idx.extend(range(base + 1,
                             min(base + block,
                                 shape[dim - 1]) + 1))
            base += nslot * block
        return idx

    def get_local_part(it, a):
        need("getLocalPart", a, 1, 1)
        if not dist_kind(a[0]):
            err("getLocalPart", "آرایهٔ توزیع‌شده لازم است")
        data = np.asarray(as_array(unwrap_dist(a[0])))
        codist = a[0].data[0][0]["Codistributor"]
        idx = [np.array(local_indices(codist, data.shape,
                                      dim + 1)) - 1
               for dim in range(data.ndim)]
        return data[np.ix_(*idx)] if idx else data

    def global_indices(it, a):
        need("globalIndices", a, 2, 3)
        dim = scalar("globalIndices", a[1], "dim", lo=1,
                     integer=True)
        lab = scalar("globalIndices", a[2], "lab", lo=1,
                     integer=True) if len(a) == 3 else 1
        if dist_kind(a[0]):
            data = np.asarray(as_array(unwrap_dist(a[0])))
            codist = a[0].data[0][0]["Codistributor"]
            shape = list(data.shape)
        elif is_codist(a[0]):
            codist = a[0]
            gs = np.asarray(codist.data[0][0]
                            .get("GlobalSize", empty()),
                            dtype=float)
            if gs.size:
                shape = [int(x) for x in gs.ravel()]
            elif "Partition" in codist.data[0][0]:
                part = np.asarray(
                    codist.data[0][0]["Partition"],
                    dtype=float)
                dim_v = np.asarray(
                    codist.data[0][0]["Dimension"],
                    dtype=float)
                cdim = int(dim_v.ravel()[0]) \
                    if dim_v.size else 2
                shape = [1, 1]
                if cdim > 2:
                    shape = [1] * cdim
                shape[cdim - 1] = int(part.sum()) \
                    if part.size else 1
            else:
                err("globalIndices",
                    "GlobalSize codistributor معلوم نیست")
        else:
            err("globalIndices",
                "آرایهٔ توزیع‌شده یا codistributor لازم است")
        if dim > len(shape):
            idx = [1]
        else:
            idx = local_indices(codist, shape, dim, lab)
        requested = it._nout_stack[-1] \
            if getattr(it, "_nout_stack", None) else 1
        if requested >= 2:
            if idx and idx == list(range(idx[0],
                                         idx[-1] + 1)):
                return multi_out(it, [sc(idx[0]),
                                      sc(idx[-1])])
            err("globalIndices",
                "بخش محلی پیوسته نیست؛ صورت تک‌خروجی بگیرید")
        return row(idx) if idx else np.empty((1, 0))

    def composite(it, a):
        need("Composite", a, 0, 1)
        n = None
        if a:
            rec = rec_of(a[0])
            if rec is not None and rec["kind"] in (
                    "pool", "bgpool"):
                n = rec["n"]
            else:
                n = scalar("Composite", a[0], "nworkers",
                           lo=1, integer=True)
        if n is None:
            n = S["pool"]["n"] \
                if S["pool"] and S["pool"]["connected"] \
                else 1
        obj = StructArray(
            ["CompositeKind", "Values"], [[{
                "CompositeKind": "Composite",
                "Values": CellArray([[empty()]
                                     for _ in range(n)])}]])
        return inject(obj, ("gather",))

    def gather729(it, a):
        if a and all(dist_kind(x) or is_composite(x)
                     for x in a):
            outs = []
            for x in a:
                if is_composite(x):
                    outs.append(x.data[0][0]["Values"])
                else:
                    outs.append(unwrap_dist(x))
            if len(outs) == 1:
                return outs[0]
            return multi_out(it, outs)
        return ORIG["gather"](it, a)

    # ---------- misc ----------
    def tic_bytes(it, a):
        need("ticBytes", a, 0, 1)
        n = pool_rec("ticBytes", a[0])["n"] if a else \
            (S["pool"]["n"]
             if S["pool"] and S["pool"]["connected"] else 0)
        return StructArray(["NumWorkers", "Bytes"],
                           [[{"NumWorkers": sc(n),
                              "Bytes": np.zeros((n, 2))}]])

    def toc_bytes(it, a):
        need("tocBytes", a, 0, 2)
        n = S["pool"]["n"] \
            if S["pool"] and S["pool"]["connected"] else 0
        for v in a:
            if is_struct(v) and "NumWorkers" in v.fields \
                    and rec_of(v) is None:
                n = int(np.asarray(
                    v.data[0][0]["NumWorkers"],
                    dtype=float).ravel()[0])
            elif is_struct(v):
                n = pool_rec("tocBytes", v)["n"]
        return np.zeros((n, 2))

    def parfor_options(it, a):
        pos, nv = parse_nv(
            "parforOptions", a,
            {"maxnumworkers", "rangepartitionmethod",
             "subrangesize", "attachedfiles",
             "additionalpaths", "autoattachfiles",
             "autoaddclientpath"})
        if len(pos) > 1:
            err("parforOptions", "شمار ورودی نادرست است")
        profile = ""
        if pos and is_struct(pos[0]):
            rec = rec_of(pos[0])
            if rec is not None and rec["kind"] == "cluster":
                profile = rec["profile"]
            elif rec is not None and rec["kind"] in (
                    "pool", "bgpool"):
                profile = rec["profile"]
            else:
                err("parforOptions",
                    "خوشه یا استخر لازم است")
        maxw = None
        if "maxnumworkers" in nv:
            arr = num("parforOptions", nv["maxnumworkers"],
                      "MaxNumWorkers")
            if arr.size == 1 and np.isinf(arr.ravel()[0]):
                maxw = float("inf")
            else:
                maxw = scalar("parforOptions",
                              nv["maxnumworkers"],
                              "MaxNumWorkers", lo=1,
                              integer=True)
        method = "auto"
        if "rangepartitionmethod" in nv:
            v = nv["rangepartitionmethod"]
            if text_of(v) is not None:
                method = text_of(v).strip()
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
        if method == "fixed" and sub is None:
            err("parforOptions",
                "RangePartitionMethod='fixed' "
                "SubrangeSize می‌خواهد")
        if sub is not None and method != "fixed":
            err("parforOptions",
                "SubrangeSize فقط با 'fixed' است")
        attached = texts("parforOptions",
                         nv["attachedfiles"], "AttachedFiles") \
            if "attachedfiles" in nv else []
        paths = texts("parforOptions",
                      nv["additionalpaths"],
                      "AdditionalPaths") \
            if "additionalpaths" in nv else []
        auto = bool(scalar("parforOptions",
                           nv["autoattachfiles"],
                           "AutoAttachFiles")) \
            if "autoattachfiles" in nv else True
        autoadd = bool(scalar("parforOptions",
                              nv["autoaddclientpath"],
                              "AutoAddClientPath")) \
            if "autoaddclientpath" in nv else True
        return StructArray(
            ["Cluster", "MaxNumWorkers",
             "RangePartitionMethod", "SubrangeSize",
             "AttachedFiles", "AdditionalPaths",
             "AutoAttachFiles", "AutoAddClientPath"], [[{
                 "Cluster": profile,
                 "MaxNumWorkers": sc(maxw)
                 if maxw is not None else sc(float("inf")),
                 "RangePartitionMethod": method,
                 "SubrangeSize": sc(sub) if sub is not None
                 else empty(),
                 "AttachedFiles": cell_of(attached),
                 "AdditionalPaths": cell_of(paths),
                 "AutoAttachFiles": lg(auto),
                 "AutoAddClientPath": lg(autoadd)}]])

    # ---------- generic overrides ----------
    PROPS = {
        "parallel.Pool": POOL_F,
        "parallel.BackgroundPool": ["NumWorkers", "Busy"],
        "parallel.Cluster": CLUSTER_F[1:],
        "parallel.Job": JOB_F,
        "parallel.Task": TASK_F,
        "parallel.Future": FUT_F,
        "distributed": ["DistributedKind", "Data",
                        "Codistributor", "GlobalSize"],
        "codistributed": ["DistributedKind", "Data",
                          "Codistributor", "GlobalSize"],
        "codistributor1d": ["Dimension", "Partition",
                            "GlobalSize"],
        "codistributor2dbc": ["LabGrid", "BlockSize",
                              "Orientation", "GlobalSize"],
        "Composite": ["Values"],
        "parallel.ParforOptions":
            ["Cluster", "MaxNumWorkers",
             "RangePartitionMethod", "SubrangeSize",
             "AttachedFiles", "AdditionalPaths",
             "AutoAttachFiles", "AutoAddClientPath"],
    }
    METHODS = {
        "parallel.Pool": list(POOL_M),
        "parallel.BackgroundPool": list(POOL_M),
        "parallel.Cluster": list(CLUSTER_M),
        "parallel.Job": list(JOB_M),
        "parallel.Task": list(TASK_M),
        "parallel.Future": list(FUT_M),
        "distributed": list(DIST_M),
        "codistributed": list(DIST_M),
        "codistributor1d": ["globalIndices"],
        "codistributor2dbc": ["globalIndices"],
        "Composite": ["gather"],
        "parallel.ParforOptions": [],
    }

    def class729(it, a):
        if a:
            oc = object_class(a[0])
            if oc:
                return oc
        return ORIG["class"](it, a)

    def isa729(it, a):
        if len(a) == 2:
            oc = object_class(a[0])
            name = text_of(a[1])
            if oc and name is not None:
                return lg(name.strip() == oc)
        return ORIG["isa"](it, a)

    def isobject729(it, a):
        if a and object_class(a[0]):
            return lg(True)
        return ORIG["isobject"](it, a)

    def properties729(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in PROPS:
                    oc = t.strip()
            if oc:
                return CellArray([[f] for f in PROPS[oc]])
        return ORIG["properties"](it, a)

    def methods729(it, a):
        if len(a) == 1:
            oc = object_class(a[0])
            if oc is None:
                t = text_of(a[0])
                if t is not None and t.strip() in METHODS:
                    oc = t.strip()
            if oc:
                return CellArray([[m] for m in METHODS[oc]])
        return ORIG["methods"](it, a)

    def shape_of(v):
        if dist_kind(v):
            data = unwrap_dist(v)
            arr = np.asarray(as_array(data)) \
                if not isinstance(data, CellArray) else None
            if arr is not None:
                return list(arr.shape)
            return list(data.shape)
        if is_composite(v):
            return [len(v.data[0][0]["Values"].data), 1]
        return None

    def size729(it, a):
        if a and shape_of(a[0]) is not None:
            shape = shape_of(a[0])
            if len(a) >= 2:
                dim = scalar("size", a[1], "dim", lo=1,
                             integer=True)
                return sc(shape[dim - 1]
                          if dim <= len(shape) else 1)
            requested = it._nout_stack[-1] \
                if getattr(it, "_nout_stack", None) else 1
            if requested >= 2:
                return multi_out(
                    it, [sc(s) for s in shape]
                    + [sc(1)] * max(0, requested
                                    - len(shape)))
            return row(shape)
        return ORIG["size"](it, a)

    def numel729(it, a):
        if a and shape_of(a[0]) is not None:
            n = 1
            for s in shape_of(a[0]):
                n *= s
            return sc(n)
        return ORIG["numel"](it, a)

    def isempty729(it, a):
        if a and shape_of(a[0]) is not None:
            return lg(any(s == 0 for s in shape_of(a[0])))
        if a and rec_of(a[0]) is not None:
            return lg(False)
        return ORIG["isempty"](it, a)

    def length729(it, a):
        if a and shape_of(a[0]) is not None:
            return sc(max(shape_of(a[0]) or [0]))
        return ORIG["length"](it, a)

    def ndims729(it, a):
        if a and shape_of(a[0]) is not None:
            return sc(max(2, len(shape_of(a[0]))))
        return ORIG["ndims"](it, a)

    # ---------- hooks ----------
    def assign_hook(value, prop, val):
        oc = object_class(value)
        if oc is None:
            if PREV_ASSIGN is not None:
                return PREV_ASSIGN(value, prop, val)
            return None
        rec = rec_of(value)
        if rec is not None:
            rec["struct"] = value
        if oc in ("parallel.Pool",
                   "parallel.BackgroundPool"):
            if prop == "IdleTimeout":
                x = scalar("parpool", val, "IdleTimeout",
                           lo=0)
                if x != int(x):
                    err("parpool",
                        "IdleTimeout عدد صحیح باشد")
                rec["idle"] = int(x)
            elif prop == "AutoAddClientPath":
                rec["autoadd"] = bool(
                    scalar("parpool", val,
                           "AutoAddClientPath"))
            elif prop == "AttachedFiles":
                rec["attached"] = texts(
                    "parpool", val, "AttachedFiles")
            else:
                err(oc, f"ویژگی '{prop}' فقط‌خواندنی است")
            sync_pool(rec)
            return value
        if oc == "parallel.Cluster":
            if prop in ("NumWorkers", "NumThreads"):
                x = scalar("parcluster", val, prop, lo=1,
                           integer=True)
                rec["nworkers" if prop == "NumWorkers"
                    else "nthreads"] = x
                rec["modified"] = True
            else:
                err(oc, f"ویژگی '{prop}' فقط‌خواندنی است")
            sync_cluster(rec)
            return value
        if oc == "parallel.Job" and prop == "Name":
            t = text_of(val)
            if t is None:
                err(oc, "Name متن باشد")
            rec["name"] = t
            sync_job(rec)
            return value
        err(oc, f"ویژگی '{prop}' فقط‌خواندنی است")

    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    BINOPS = {"+": np.add, "-": np.subtract,
              ".*": np.multiply, "./": np.divide,
              ".^": np.power, "*": np.matmul, "/": None,
              "^": None, "==": np.equal, "~=": np.not_equal,
              "<": np.less, "<=": np.less_equal,
              ">": np.greater, ">=": np.greater_equal,
              "&": np.logical_and, "|": np.logical_or}

    def binop_hook(op, x, y):
        if dist_kind(x) or dist_kind(y):
            if op not in BINOPS:
                return None
            kind = dist_kind(x) or dist_kind(y)
            codist = (x if dist_kind(x) else y) \
                .data[0][0]["Codistributor"]
            xv = np.asarray(as_array(unwrap_dist(x))) \
                if dist_kind(x) else np.asarray(as_array(x))
            yv = np.asarray(as_array(unwrap_dist(y))) \
                if dist_kind(y) else np.asarray(as_array(y))
            try:
                if op == "/":
                    out = xv / yv if yv.size == 1 else \
                        xv @ np.linalg.inv(yv)
                elif op == "^":
                    out = np.linalg.matrix_power(
                        xv, int(np.asarray(yv).ravel()[0]))
                else:
                    out = BINOPS[op](xv, yv)
            except Exception as ex:
                raise EvalError(
                    f"عملگر {op} روی distributed: {ex}")
            return dist_wrap(kind, np.asarray(out), codist)
        if PREV_BINOP is not None:
            return PREV_BINOP(op, x, y)
        return None

    def unop_hook(op, v):
        if dist_kind(v):
            data = np.asarray(as_array(unwrap_dist(v)))
            if op == "-":
                out = -data
            elif op == "+":
                out = data
            elif op == "~":
                out = data == 0
            else:
                return None
            return dist_wrap(dist_kind(v), out,
                             v.data[0][0]["Codistributor"])
        if PREV_UNOP is not None:
            return PREV_UNOP(op, v)
        return None

    def transpose_hook(v, conjugate):
        if dist_kind(v):
            data = np.asarray(as_array(unwrap_dist(v)))
            out = np.swapaxes(data, 0, 1) if data.ndim > 2 \
                else data.T
            if conjugate and np.iscomplexobj(out):
                out = np.conj(out)
            return dist_wrap(dist_kind(v), np.array(out))
        if PREV_TRANSPOSE is not None:
            return PREV_TRANSPOSE(v, conjugate)
        return None

    _mr._SYS_BINOP_HOOK = binop_hook
    _mr._SYS_UNOP_HOOK = unop_hook
    _mr._FIXED_TRANSPOSE_HOOK = transpose_hook

    def struct_call_hook(it, obj):
        if dist_kind(obj):
            def evaluator(args):
                data = np.asarray(
                    as_array(unwrap_dist(obj)))
                if len(args) == 1:
                    idx = np.asarray(as_array(args[0]),
                                     dtype=float)
                    if idx.size == 0:
                        return dist_wrap(
                            dist_kind(obj),
                            data.ravel(order="F"))
                    sel = data.ravel(order="F")[
                        idx.astype(int).ravel() - 1]
                    return dist_wrap(dist_kind(obj),
                                     sel.reshape(idx.shape))
                sel = []
                for dim, arg in enumerate(args):
                    arr = np.asarray(as_array(arg),
                                     dtype=float)
                    if arr.size == 0:
                        sel.append(slice(None))
                    else:
                        sel.append(
                            arr.astype(int).ravel() - 1)
                out = data[np.ix_(*sel)] \
                    if len(sel) == data.ndim else \
                    data[tuple(sel)]
                # scalar index keeps MATLAB shape via ix_
                return dist_wrap(dist_kind(obj),
                                 np.asarray(out))
            return evaluator
        if PREV_CALL is not None:
            return PREV_CALL(it, obj)
        return None

    _mr._STRUCT_CALL_HOOK = struct_call_hook

    # ---------- registration ----------
    NEW = {
        "codistributor2dbc": codistributor2dbc,
        "Composite": composite,
        "getCodistributor": get_codistributor,
        "getLocalPart": get_local_part,
        "globalIndices": global_indices,
        "findJob": find_job,
        "findTask": find_task,
        "demote": demote,
        "promote": promote,
        "recreate": recreate,
        "saveProfile": save_profile,
        "saveAsProfile": save_as_profile,
        "backgroundPool": background_pool,
    }
    HELP_NEW = {
        "codistributor2dbc": (
            "cd = codistributor2dbc([2 2],4)\n"
            "طرح توزیع دوبعدی block-cyclic با LabGrid و "
            "BlockSize و Orientation.\n"
            "مثال: cd=codistributor2dbc([2 2],4);"
            " s=cd.BlockSize;"),
        "Composite": (
            "c = Composite(nworkers)\n"
            "متغیرهای کارگرها از سمت کلاینت؛ gather آن را "
            "سلول می‌کند.\n"
            "مثال: c=Composite(2); s=numel(gather(c));"),
        "getCodistributor": (
            "cd = getCodistributor(C)\n"
            "codistributor آرایهٔ توزیع‌شده.\n"
            "مثال: d=codistributed([1 2;3 4],"
            "codistributor1d(2,[1,1]));"
            " cd=getCodistributor(d); s=cd.Dimension;"),
        "getLocalPart": (
            "L = getLocalPart(C)\n"
            "بخش محلی کارگر ۱ از آرایهٔ توزیع‌شده.\n"
            "مثال: d=codistributed([1 2;3 4],"
            "codistributor1d(2,[1,1]));"
            " s=getLocalPart(d);"),
        "globalIndices": (
            "K = globalIndices(C,dim[,lab])\n"
            "شاخص‌های سراسری بخش محلی در بُعد dim.\n"
            "مثال: cd=codistributor1d(2,[6,6,5,5],"
            "[2,22]); s=globalIndices(cd,2,3);"),
        "findJob": (
            "jobs = findJob(c)\n"
            "کارهای خوشه؛ چهارخروجی pending/queued/"
            "running/finished.\n"
            "مثال: c=parcluster; j=createJob(c);"
            " s=numel(findJob(c));"),
        "findTask": (
            "tasks = findTask(j)\n"
            "وظیفه‌های کار به ترتیب ساخت.\n"
            "مثال: j=createJob(parcluster);"
            " createTask(j,@plus,1,{2,3});"
            " s=numel(findTask(j));"),
        "demote": (
            "demote(job)\n"
            "کار pending را یک پله در صف عقب می‌برد.\n"
            "مثال: j1=createJob(parcluster);"
            " j2=createJob(parcluster); demote(j1); s=1;"),
        "promote": (
            "promote(job)\n"
            "کار pending را یک پله در صف جلو می‌برد.\n"
            "مثال: j1=createJob(parcluster);"
            " j2=createJob(parcluster); promote(j2); s=1;"),
        "recreate": (
            "j2 = recreate(j)\n"
            "کار تازهٔ pending از کار موجود.\n"
            "مثال: j=createJob(parcluster);"
            " createTask(j,@plus,1,{2,3});"
            " j2=recreate(j); s=j2.State;"),
        "saveProfile": (
            "saveProfile(c)\n"
            "ویژگی‌های خوشه را در پروفایلش ذخیره می‌کند "
            "(فقط نشست جاری در تراز).\n"
            "مثال: c=parcluster; c.NumWorkers=2;"
            " saveProfile(c); s=c.Modified;"),
        "saveAsProfile": (
            "saveAsProfile(c,'name')\n"
            "ویژگی‌های خوشه را با نام تازه ذخیره می‌کند "
            "(فقط نشست جاری در تراز).\n"
            "مثال: c=parcluster;"
            " saveAsProfile(c,'taraz729'); s=c.Profile;"),
        "backgroundPool": (
            "p = backgroundPool\n"
            "استخر پس‌زمینه؛ در تراز سریال است.\n"
            "مثال: p=backgroundPool; s=p.NumWorkers>0;"),
    }
    OVERRIDES = {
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
        "ticBytes": tic_bytes, "tocBytes": toc_bytes,
        "parforOptions": parfor_options,
        "listAutoAttachedFiles": list_auto,
        "addAttachedFiles": add_attached,
        "updateAttachedFiles": update_attached,
        "deleteAttachedFiles": delete_attached,
        "class": class729, "isa": isa729,
        "isobject": isobject729,
        "properties": properties729,
        "methods": methods729, "delete": delete729,
        "gather": gather729, "wait": wait729,
        "diary": diary729, "load": load729,
        "size": size729, "numel": numel729,
        "isempty": isempty729, "length": length729,
        "ndims": ndims729,
    }
    # help examples that changed contract in this step
    HELP_FIX = {
        "cancel": (
            "cancel(f)\n"
            "لغو Future یا کار یا وظیفهٔ در انتظار؛ "
            "خروجی ندارد.\n"
            "مثال: f=parfeval(@(x) x,1,5); cancel(f);"
            " s=f.State;"),
        "submit": (
            "submit(j)\n"
            "فرستادن کار؛ در تراز سریال اجرا و finished "
            "می‌شود و خروجی ندارد.\n"
            "مثال: j=createJob(parcluster);"
            " createTask(j,@plus,1,{2,3}); submit(j);"
            " r=fetchOutputs(j); s=r{1};"),
        "addAttachedFiles": (
            "addAttachedFiles(p,files)\n"
            "چسباندن فایل به استخر؛ شیء "
            "درجا به‌روز می‌شود.\n"
            "مثال: p=parpool(2);"
            " addAttachedFiles(p,'data.m');"
            " s=numel(p.AttachedFiles);"),
        "updateAttachedFiles": (
            "updateAttachedFiles(p)\n"
            "به‌روزکردن فایل‌های چسبیدهٔ استخر.\n"
            "مثال: p=parpool(2); updateAttachedFiles(p);"
            " s=p.NumWorkers;"),
        "deleteAttachedFiles": (
            "deleteAttachedFiles(p,files)\n"
            "برداشتن فایل چسبیده از استخر.\n"
            "مثال: p=parpool(2);"
            " addAttachedFiles(p,{'a.m','b.m'});"
            " deleteAttachedFiles(p,'a.m');"
            " s=numel(p.AttachedFiles);"),
        "parfeval": (
            "f = parfeval(fcn,nout,...)\n"
            "Future معوق سریال؛ State تا fetchOutputs "
            "'queued' است.\n"
            "مثال: f=parfeval(@(x) x.^2,1,3);"
            " s=fetchOutputs(f);"),
        "gather": (
            "X = gather(A)\n"
            "آرایهٔ distributed و codistributed و "
            "Composite و gpuArray و tall را به فضای محلی "
            "می‌آورد.\n"
            "مثال: s=gather(distributed([1 2]));"),
    }
    out = {}
    for nm, fn in OVERRIDES.items():
        arity = _mr.BUILTIN_ARITY[nm]
        if nm in ("cancel", "submit"):
            arity = (-1, 0)
        out[nm] = (fn, HELP_FIX.get(nm, _mr.BUILTIN_HELP[nm]),
                   arity, cat)
    ARITY_NEW = {"globalIndices": (-1, 2),
                 "findJob": (-1, 4), "findTask": (-1, 3),
                 "demote": (-1, 0), "promote": (-1, 0),
                 "saveProfile": (-1, 0),
                 "saveAsProfile": (-1, 0),
                 "backgroundPool": (0, 1),
                 "Composite": (0, 1)}
    for nm, fn in NEW.items():
        out[nm] = (fn, HELP_NEW[nm],
                   ARITY_NEW.get(nm, (-1, 1)), cat)
    return out
