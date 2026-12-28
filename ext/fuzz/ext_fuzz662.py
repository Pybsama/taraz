"""گام ۶۶۲ — هستهٔ SimEvents (لاین ۲).

نامزد نخست فهرست لاین همین جعبه بود و دست‌کم ۲۰ نام مستند
غایب داشت، پس به نامزد بعدی نرفتیم: SimEvents بیشتر کتابخانهٔ
بلاک سیمولینک است، اما هستهٔ برنامه‌نویسی‌اش کلاس
matlab.DiscreteEventSystem و تابع simevents است و هر ۲۵ نام
زیر پیش از ساخت با مفسر غایب راستی‌آزمایی شد (builtin در آغاز
لاین ۵۲۰۶؛ لاین‌های موازی شمار کل را جابه‌جا می‌کنند و افزودهٔ
این فایل دقیقاً ۲۵ است): simevents و entityType و چهار ذخیرهٔ
queueFIFO/queueLIFO/queuePriority/queueSysPriority و نه سازندهٔ
رویداد eventGenerate/eventIterate/eventTimer/eventForward/
eventDestroy/eventTestEntry/eventAcquireResource/
eventReleaseResource/eventReleaseAllResources و شش لغو
cancelDestroy/cancelForward/cancelGenerate/cancelIterate/
cancelTimer/cancelAcquireResource و resourceType و
resourceSpecification و initResourceArray و initEventArray.
قراردادها از صفحهٔ رسمی کلاس و صفحهٔ هر نام در MathWorks
خوانده شد: entityType(name[,datatype[,dimensions[,complexity]]])
با پیچیدگی false/0 حقیقی و true/مثبت مختلط و اندازهٔ پیش‌فرض
۱ و حقیقی هنگام دادن datatype؛ queueFIFO/LIFO(entityType,
capacity) و queuePriority(entityType,capacity,key,order) و
queueSysPriority(entityType,capacity,order) با order از
ascending/descending؛ eventGenerate(storageID,tag,delay,
priority) با priority صحیح مثبت و کوچک‌تر یعنی مهم‌تر؛
eventIterate(storageID,tag,priority) (مثال رسمی صورت دوآرگومانی
را هم نشان می‌دهد)؛ eventTimer(tag,delay)؛
eventForward(locationType,locationIndex,delay) با locationType
از storage/output؛ eventDestroy()؛ eventTestEntry(storageId)؛
eventAcquireResource/eventReleaseResource(resourceSpec,tag)؛
eventReleaseAllResources(tag)؛ لغوها با همان شناسهٔ رویداد
اصلی (cancelForward(destinationType,destinationID) و
cancelGenerate/cancelIterate(storageID,tag) و
cancelTimer/cancelAcquireResource(tag) و cancelDestroy())؛
resourceType(entityType,resourceNames)؛
resourceSpecification(resource,amount) که خروجی‌اش بردار
ساختارهاست و چند منبع را هم می‌گیرد؛ initResourceArray و
initEventArray آرایهٔ خالی هم‌فیلد برای الحاق می‌سازند؛
simevents کتابخانهٔ اصلی را باز می‌کند. فیلدهای رویداد
type/delay/priority/Storage/tag از صفحهٔ رسمی entry آمده است.
انحراف‌ها D1 تا D8 در fuzz662-fa.md. ثبت با glob خودکار
ext_*.py؛ mr.py دست نخورد و هیچ نام موجودی override نمی‌شود.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    cat = "رویداد گسسته"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one(x):
        return np.array([[float(x)]])

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def struct_row(dicts):
        fields = list(dicts[0].keys())
        return StructArray(fields, [[dict(d) for d in dicts]])

    def text_arg(name, v, what, allow_empty=False):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip() if not allow_empty else t
        if not allow_empty and not t:
            err(name, f"{what} تهی نیست")
        return t

    def num_mat(name, v, what="ورودی"):
        if isinstance(v, (CellArray, StructArray,
                          StringArray)) or text_of(v) is not None:
            err(name, f"{what} ماتریس عددی است")
        a = np.asarray(as_array(v), dtype=float)
        if a.ndim == 0:
            a = a.reshape(1, 1)
        return a

    def scalar(name, v, what="ورودی"):
        a = num_mat(name, v, what).ravel()
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a[0])

    def pos_int(name, v, what):
        x = scalar(name, v, what)
        if x < 1 or x != round(x) or not np.isfinite(x):
            err(name, f"{what} صحیح مثبت است")
        return x

    def delay_arg(name, v):
        x = scalar(name, v, "delay")
        if x < 0 or not np.isfinite(x):
            err(name, "delay نامنفی و متناهی است")
        return x

    def tag_arg(name, v):
        return text_arg(name, v, "tag", allow_empty=True)

    def is_struct(v):
        return isinstance(v, StructArray) and v.shape == (1, 1)

    def sdict(v):
        return v.data[0][0] if is_struct(v) else {}

    def se_class(v):
        c = sdict(v).get("SEClass")
        return c if isinstance(c, str) else None

    def entity_name(name, v):
        # documented examples pass the type name as text; an
        # entityType struct is accepted and reduced to its name
        if se_class(v) == "entityType":
            return sdict(v)["name"]
        return text_arg(name, v, "entityType")

    def text_list(name, v, what):
        if isinstance(v, StringArray):
            return [str(x) for row in v.data for x in row]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for c in row:
                    out.append(text_arg(name, c, what))
            return out
        return [text_arg(name, v, what)]

    # ---------- simevents / entityType ----------
    def b_simevents(it, a):
        if a:
            err("simevents", "simevents() آرگومان نمی‌گیرد")
        # D2/D8: documented call opens the GUI library and
        # returns nothing; here a descriptive struct stands in.
        return struct({"Name": "SimEvents",
                       "Library": "simevents",
                       "SEClass": "library"})

    def b_entity_type(it, a):
        name = "entityType"
        if not 1 <= len(a) <= 4:
            err(name, "entityType(name,datatype,dimensions,"
                      "complexity)")
        # inherited type/dimension/complexity stay empty (D8)
        d = {"name": text_arg(name, a[0], "name"),
             "dataType": "", "size": np.zeros((0, 0)),
             "complexity": np.zeros((0, 0)),
             "SEClass": "entityType"}
        if len(a) >= 2:
            d["dataType"] = text_arg(name, a[1], "datatype")
            d["size"] = np.array([[1.0, 1.0]])
            d["complexity"] = one(0)
        if len(a) >= 3:
            dims = num_mat(name, a[2], "dimensions").ravel()
            if dims.size == 0 or np.any(dims < 1) or \
                    np.any(dims != np.round(dims)) or \
                    not np.all(np.isfinite(dims)):
                err(name, "dimensions بردار صحیح مثبت است")
            d["size"] = dims.reshape(1, -1)
        if len(a) >= 4:
            x = scalar(name, a[3], "complexity")
            if x < 0 or not np.isfinite(x):
                err(name, "complexity منطقی یا نامنفی است")
            d["complexity"] = one(1 if x > 0 else 0)
        return struct(d)

    # ---------- storage ----------
    def capacity_arg(name, v):
        x = scalar(name, v, "capacity")
        if np.isinf(x) and x > 0:
            return x
        if x < 1 or x != round(x):
            err(name, "capacity صحیح مثبت یا Inf است")
        return x

    def order_arg(name, v):
        t = text_arg(name, v, "order").lower()
        if t not in ("ascending", "descending"):
            err(name, "order یکی از ascending/descending است")
        return t

    def storage(name, entity, capacity, kind, key="",
                order=""):
        return struct({
            "entityType": entity_name(name, entity),
            "capacity": one(capacity), "type": kind,
            "key": key, "order": order,
            "SEClass": "storage"})

    def make_queue(kind):
        def fn(it, a):
            name = "queue" + kind
            want = {"FIFO": 2, "LIFO": 2, "Priority": 4,
                    "SysPriority": 3}[kind]
            if len(a) != want:
                err(name, f"{name} {want} آرگومان می‌گیرد")
            cap = capacity_arg(name, a[1])
            if kind == "Priority":
                return storage(name, a[0], cap, kind,
                               text_arg(name, a[2], "key"),
                               order_arg(name, a[3]))
            if kind == "SysPriority":
                return storage(name, a[0], cap, kind, "",
                               order_arg(name, a[2]))
            return storage(name, a[0], cap, kind)
        return fn

    # ---------- resources ----------
    RES_FIELDS = ["resource", "amount", "SEClass"]

    def b_resource_spec(it, a):
        name = "resourceSpecification"
        if len(a) != 2:
            err(name, "resourceSpecification(resource,amount)")
        resources = text_list(name, a[0], "resource")
        amounts = num_mat(name, a[1], "amount").ravel()
        if amounts.size == 1 and len(resources) > 1:
            amounts = np.full(len(resources), amounts[0])
        if amounts.size != len(resources):
            err(name, "amount با شمار منابع می‌خواند")
        dicts = []
        for r, amt in zip(resources, amounts):
            if amt < 1 or amt != round(amt) or \
                    not np.isfinite(amt):
                err(name, "amount صحیح مثبت است")
            dicts.append({"resource": r, "amount": one(amt),
                          "SEClass": "resourceSpecification"})
        return struct_row(dicts)

    def b_resource_type(it, a):
        name = "resourceType"
        if len(a) != 2:
            err(name, "resourceType(entityType,resourceNames)")
        names = text_list(name, a[1], "resourceNames")
        if not names:
            err(name, "resourceNames تهی نیست")
        return struct({
            "entityType": entity_name(name, a[0]),
            "resourceNames": CellArray([names]),
            "SEClass": "resourceType"})

    def b_init_resource_array(it, a):
        if a:
            err("initResourceArray",
                "initResourceArray() آرگومان نمی‌گیرد")
        return StructArray(RES_FIELDS, [[]])

    def check_resource_spec(name, v):
        if not isinstance(v, StructArray) or \
                list(v.fields) != RES_FIELDS:
            err(name, "resourceSpec از resourceSpecification "
                      "یا initResourceArray است")
        for row in v.data:
            for d in row:
                if d.get("SEClass") != "resourceSpecification":
                    err(name, "resourceSpec از "
                              "resourceSpecification است")
        return v

    # ---------- events ----------
    EVENT_FIELDS = ["type", "delay", "priority", "Storage",
                    "tag", "locationType", "locationIndex",
                    "resourceSpec", "SEClass"]

    def event(kind, delay=0.0, priority=None, storage_id=None,
              tag="", location_type="", location_index=None,
              resource_spec=None):
        return struct({
            "type": kind, "delay": one(delay),
            "priority": (one(priority) if priority is not None
                         else np.zeros((0, 0))),
            "Storage": (one(storage_id)
                        if storage_id is not None
                        else np.zeros((0, 0))),
            "tag": tag, "locationType": location_type,
            "locationIndex": (one(location_index)
                              if location_index is not None
                              else np.zeros((0, 0))),
            "resourceSpec": (CellArray([[resource_spec]])
                             if resource_spec is not None
                             else np.zeros((0, 0))),
            "SEClass": "event"})

    def b_init_event_array(it, a):
        if a:
            err("initEventArray",
                "initEventArray() آرگومان نمی‌گیرد")
        return StructArray(EVENT_FIELDS, [[]])

    def b_event_generate(it, a):
        name = "eventGenerate"
        if len(a) != 4:
            err(name, "eventGenerate(storageID,tag,delay,"
                      "priority)")
        return event("generate", delay_arg(name, a[2]),
                     pos_int(name, a[3], "priority"),
                     pos_int(name, a[0], "storageID"),
                     tag_arg(name, a[1]))

    def b_event_iterate(it, a):
        name = "eventIterate"
        if not 2 <= len(a) <= 3:
            err(name, "eventIterate(storageID,tag,priority)")
        # documented example also shows the two-argument form;
        # its default priority is not stated (D8: left empty)
        priority = (pos_int(name, a[2], "priority")
                    if len(a) == 3 else None)
        return event("iterate", 0.0, priority,
                     pos_int(name, a[0], "storageID"),
                     tag_arg(name, a[1]))

    def b_event_timer(it, a):
        name = "eventTimer"
        if len(a) != 2:
            err(name, "eventTimer(tag,delay)")
        return event("timer", delay_arg(name, a[1]),
                     tag=tag_arg(name, a[0]))

    def location_args(name, a):
        kind = text_arg(name, a[0], "locationType").lower()
        if kind not in ("storage", "output"):
            err(name, "locationType یکی از storage/output است")
        return kind, pos_int(name, a[1], "locationIndex")

    def b_event_forward(it, a):
        name = "eventForward"
        if len(a) != 3:
            err(name, "eventForward(locationType,"
                      "locationIndex,delay)")
        kind, idx = location_args(name, a)
        return event("forward", delay_arg(name, a[2]),
                     location_type=kind, location_index=idx)

    def b_event_destroy(it, a):
        if a:
            err("eventDestroy", "eventDestroy() آرگومان نمی‌گیرد")
        return event("destroy")

    def b_event_test_entry(it, a):
        name = "eventTestEntry"
        if len(a) != 1:
            err(name, "eventTestEntry(storageId)")
        return event("testEntry",
                     storage_id=pos_int(name, a[0],
                                        "storageId"))

    def make_resource_event(kind):
        def fn(it, a):
            name = "event" + kind
            if len(a) != 2:
                err(name, f"{name}(resourceSpec,tag)")
            spec = check_resource_spec(name, a[0])
            return event(kind[0].lower() + kind[1:],
                         tag=tag_arg(name, a[1]),
                         resource_spec=spec)
        return fn

    def b_event_release_all(it, a):
        name = "eventReleaseAllResources"
        if len(a) != 1:
            err(name, "eventReleaseAllResources(tag)")
        return event("releaseAllResources",
                     tag=tag_arg(name, a[0]))

    # ---------- cancels ----------
    def b_cancel_destroy(it, a):
        if a:
            err("cancelDestroy",
                "cancelDestroy() آرگومان نمی‌گیرد")
        return event("cancelDestroy")

    def b_cancel_forward(it, a):
        name = "cancelForward"
        if len(a) != 2:
            err(name, "cancelForward(destinationType,"
                      "destinationID)")
        kind, idx = location_args(name, a)
        return event("cancelForward", location_type=kind,
                     location_index=idx)

    def make_cancel_storage(kind):
        def fn(it, a):
            name = "cancel" + kind
            if len(a) != 2:
                err(name, f"{name}(storageID,tag)")
            return event(name, storage_id=pos_int(
                name, a[0], "storageID"), tag=tag_arg(name, a[1]))
        return fn

    def make_cancel_tag(kind):
        def fn(it, a):
            name = "cancel" + kind
            if len(a) != 1:
                err(name, f"{name}(tag)")
            return event(name, tag=tag_arg(name, a[0]))
        return fn

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("simevents", b_simevents,
        "simevents\nکتابخانهٔ اصلی SimEvents را باز می‌کند "
        "(اینجا ساختار توصیفی برمی‌گردد، D2).\n"
        "مثال: lib=simevents(); s=strcmp(lib.Name,'SimEvents')",
        (0, 1))
    reg("entityType", b_entity_type,
        "entitytype = entityType(name,datatype,dimensions,"
        "complexity)\nنوع موجودیت؛ complexity برابر false/0 "
        "حقیقی و true/مثبت مختلط است.\n"
        "مثال: t=entityType('Car','double',[2 3],true); "
        "s=t.complexity", (-1, 1))
    for kind, fa, ex in (
            ("FIFO", "ذخیرهٔ صف FIFO",
             "st=queueFIFO('Car',25); s=st.capacity"),
            ("LIFO", "ذخیرهٔ پشتهٔ LIFO",
             "st=queueLIFO('Car',25); s=st.capacity"),
            ("Priority", "صف اولویت با کلید ویژگی موجودیت",
             "st=queuePriority('Car',25,'age','ascending'); "
             "s=st.capacity"),
            ("SysPriority", "صف اولویت سیستمی موجودیت",
             "st=queueSysPriority('Car',25,'ascending'); "
             "s=st.capacity")):
        reg("queue" + kind, make_queue(kind),
            f"storage = queue{kind}(entityType,capacity"
            + (",key,order" if kind == "Priority"
               else ",order" if kind == "SysPriority" else "")
            + ")\n" + fa + ".\nمثال: " + ex, (-1, 1))
    reg("eventGenerate", b_event_generate,
        "event = eventGenerate(storageID,tag,delay,priority)\n"
        "رویداد تولید موجودیت؛ priority صحیح مثبت و کوچک‌تر "
        "مهم‌تر است.\n"
        "مثال: e=eventGenerate(3,'seed',0.5,200); s=e.priority",
        (4, 1))
    reg("eventIterate", b_event_iterate,
        "event = eventIterate(storageID,tag,priority)\n"
        "رویداد پیمایش موجودیت‌های یک ذخیره.\n"
        "مثال: e=eventIterate(2,'search',10); s=e.Storage",
        (-1, 1))
    reg("eventTimer", b_event_timer,
        "event = eventTimer(tag,delay)\nرویداد تایمر موجودیت.\n"
        "مثال: e=eventTimer('timeout',3.0); s=e.delay", (2, 1))
    reg("eventForward", b_event_forward,
        "event = eventForward(locationType,locationIndex,"
        "delay)\nرویداد فرستادن موجودیت به storage یا output.\n"
        "مثال: e=eventForward('output',1,0.8); s=e.delay",
        (3, 1))
    reg("eventDestroy", b_event_destroy,
        "event = eventDestroy()\nرویداد نابودی موجودیت جاری.\n"
        "مثال: e=eventDestroy(); s=e.delay", (0, 1))
    reg("eventTestEntry", b_event_test_entry,
        "event = eventTestEntry(storageId)\nرویداد بازآزمایی "
        "ورود موجودیت به ذخیره.\n"
        "مثال: e=eventTestEntry(2); s=e.Storage", (1, 1))
    for kind, fa in (("AcquireResource", "گرفتن منبع"),
                     ("ReleaseResource", "رهاکردن منبع")):
        reg("event" + kind, make_resource_event(kind),
            f"event = event{kind}(resourceSpec,tag)\n"
            f"رویداد {fa} از resourceSpecification.\n"
            f"مثال: e=event{kind}("
            "resourceSpecification('Test1',1),'TestTag'); "
            "s=numel(e.resourceSpec{1})", (2, 1))
    reg("eventReleaseAllResources", b_event_release_all,
        "event = eventReleaseAllResources(tag)\nرویداد رهاکردن "
        "همهٔ منابع گرفته‌شدهٔ موجودیت.\n"
        "مثال: e=eventReleaseAllResources('releaseAll'); "
        "s=e.delay", (1, 1))
    reg("cancelDestroy", b_cancel_destroy,
        "event = cancelDestroy()\nلغو رویداد نابودی زمان‌بندی‌شده.\n"
        "مثال: e=cancelDestroy(); s=e.delay", (0, 1))
    reg("cancelForward", b_cancel_forward,
        "event = cancelForward(destinationType,destinationID)\n"
        "لغو رویداد فرستادن زمان‌بندی‌شده.\n"
        "مثال: e=cancelForward('storage',2); s=e.locationIndex",
        (2, 1))
    for kind, fa in (("Generate", "تولید"), ("Iterate", "پیمایش")):
        reg("cancel" + kind, make_cancel_storage(kind),
            f"event = cancel{kind}(storageID,tag)\n"
            f"لغو رویداد {fa} زمان‌بندی‌شده.\n"
            f"مثال: e=cancel{kind}(3,'seed'); s=e.Storage",
            (2, 1))
    for kind, fa in (("Timer", "تایمر"),
                     ("AcquireResource", "گرفتن منبع")):
        reg("cancel" + kind, make_cancel_tag(kind),
            f"event = cancel{kind}(tag)\n"
            f"لغو رویداد {fa} زمان‌بندی‌شده.\n"
            f"مثال: e=cancel{kind}('timeout'); s=e.delay",
            (1, 1))
    reg("resourceType", b_resource_type,
        "resType = resourceType(entityType,resourceNames)\n"
        "منابعی که یک نوع موجودیت می‌گیرد.\n"
        "مثال: r=resourceType('Part',{'Test1','Test2'}); "
        "s=numel(r.resourceNames)", (2, 1))
    reg("resourceSpecification", b_resource_spec,
        "resRequest = resourceSpecification(resource,amount)\n"
        "مشخصهٔ منبع و مقدار برای گرفتن یا رهاکردن؛ چند منبع "
        "هم می‌گیرد.\n"
        "مثال: r=resourceSpecification('Resource1',2); "
        "s=r.amount", (2, 1))
    reg("initResourceArray", b_init_resource_array,
        "resArray = initResourceArray()\nآرایهٔ خالی مشخصهٔ منبع "
        "برای الحاق.\n"
        "مثال: r=[initResourceArray() "
        "resourceSpecification('Test1',1)]; s=numel(r)", (0, 1))
    reg("initEventArray", b_init_event_array,
        "eventArray = initEventArray()\nآرایهٔ خالی رویداد برای "
        "الحاق.\n"
        "مثال: e=[initEventArray() eventDestroy()]; s=numel(e)",
        (0, 1))
    return S
