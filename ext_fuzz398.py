"""گام ۳۹۸ — نام‌های نبودهٔ خانوادهٔ تولید تصادفی (Lane 2).

شاهد (fuzz398_rng.py، سه بذر 398398 و 2718 و 42): فازینگ
دیفرانسیلی خانوادهٔ rand/randn/randi/randperm/rng در برابر
قرارداد مستند MathWorks و نظریهٔ احتمال و SciPy؛ شش نام مستند
غایب بود و همین‌جا ساخته شدند: RandStream و sobolset و
haltonset و net و scramble و lhsnorm. نقص‌های هستهٔ مانده در
fuzz398-fa.md فهرست‌اند و این ماژول نام موجود را override
نمی‌کند؛ از جمله rand(stream,...) هنوز هسته می‌خواهد و در
کاتالوگ است.

قراردادها: RandStream(type) و صورت نام‌مقدار Seed و NumStreams
و StreamIndex و Antithetic و FullPrecision و NormalTransform
ساختار ویژگی می‌دهد (Type و Seed و State و جز آن)؛ sobolset(d)
با Skip=0 و Leap=0 و haltonset(d) با Skip=1000 و Leap=100
پیش‌فرض مستند؛ net(p,n) نقاط را با Skip و Leap می‌سازد
(سوبول از scipy.stats.qmc، هالتون با وارون رادیکال دقیق)؛
scramble(p,method) روش را می‌نشاند و net درهم‌سازی رقمی
قطعی تراز را اعمال می‌کند (مقدار دقیق متلب نیست، چون درهم‌سازی
متلب تصادفی است؛ بازه و طبقه‌بندی حفظ می‌شود)؛ lhsnorm(mu,
sigma,n) نمونهٔ لاتین نرمال چندمتغیره از جریان rng مفسر است.
"""


def register(H):
    import math

    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    text_of = H["text_of"]
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(msg)

    def num(x):
        return np.array([[float(x)]])

    def struct(fields):
        return StructArray(list(fields), [[fields]])

    def scalar_int(name, v, lo=None):
        try:
            a = np.asarray(H["as_array"](v), dtype=float)
        except Exception:
            err(f"{name}: ورودی عددی می‌خواهد")
        if a.size != 1 or not np.isfinite(a).all() \
                or float(a.ravel()[0]) != int(a.ravel()[0]):
            err(f"{name}: عدد صحیح اسکالر می‌خواهد")
        k = int(a.ravel()[0])
        if lo is not None and k < lo:
            err(f"{name}: عدد صحیح دست‌کم {lo} می‌خواهد")
        return k

    def logical(name, v):
        a = np.asarray(H["as_array"](v))
        if a.size != 1:
            err(f"{name}: logical اسکالر می‌خواهد")
        return bool(a.ravel()[0])

    def name_values(name, args, allowed):
        opts = {}
        if len(args) % 2:
            err(f"{name}: جفت نام‌مقدار می‌خواهد")
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None or key.lower() not in allowed:
                err(f"{name}: گزینهٔ ناشناخته")
            key = key.lower()
            if key in opts:
                err(f"{name}: گزینهٔ تکراری")
            opts[key] = args[i + 1]
        return opts

    # ---------- RandStream ----------
    _STREAM_TYPES = (
        "mt19937ar", "dsfmt19937", "mrg32k3a", "mlfg6331_64",
        "mlfg10937_64", "philox4x32_10", "threefry4x64_20",
        "shr3cong", "swb2712", "mcg16807", "mt2203",
    )
    _STATE_LEN = {"mt19937ar": 625, "dsfmt19937": 382,
                  "mrg32k3a": 6, "mcg16807": 1, "shr3cong": 1}

    def rand_stream(it, args):
        if not args:
            err("RandStream: RandStream(type) می‌خواهد")
        typ = text_of(args[0])
        if typ is None or typ.lower() not in _STREAM_TYPES:
            err("RandStream: نوع مولد ناشناخته است")
        typ = typ.lower()
        opts = name_values("RandStream", args[1:], {
            "seed", "numstreams", "streamindex", "antithetic",
            "fullprecision", "normaltransform"})
        seed = scalar_int("RandStream Seed", opts["seed"], 0) \
            if "seed" in opts else 0
        if seed >= 2 ** 32:
            err("RandStream: Seed کمتر از 2^32 است")
        nstreams = scalar_int("RandStream NumStreams",
                              opts["numstreams"], 1) \
            if "numstreams" in opts else 1
        index = scalar_int("RandStream StreamIndex",
                           opts["streamindex"], 1) \
            if "streamindex" in opts else 1
        if index > nstreams:
            err("RandStream: StreamIndex از NumStreams بزرگ‌تر نیست")
        antithetic = logical("RandStream Antithetic",
                             opts["antithetic"]) \
            if "antithetic" in opts else False
        full = logical("RandStream FullPrecision",
                       opts["fullprecision"]) \
            if "fullprecision" in opts else True
        transform = "Ziggurat"
        if "normaltransform" in opts:
            t = text_of(opts["normaltransform"])
            if t is None or t.lower() not in (
                    "ziggurat", "polar", "inversion"):
                err("RandStream: NormalTransform ناشناخته است")
            transform = t[0].upper() + t[1:].lower()
        # حالت قطعی تراز از بذر و شاخص جریان؛ حالت بومی مولد متلب
        # نیست و تولید از جریان در کاتالوگ نقص هسته است.
        gen = np.random.default_rng(
            np.random.SeedSequence([seed, index, len(typ)]))
        state = gen.integers(0, 2 ** 32,
                             size=_STATE_LEN.get(typ, 16),
                             dtype=np.uint64).astype(float)
        return struct({
            "Type": typ,
            "Seed": num(seed),
            "NumStreams": num(nstreams),
            "StreamIndex": num(index),
            "Antithetic": np.array([[antithetic]], dtype=bool),
            "FullPrecision": np.array([[full]], dtype=bool),
            "NormalTransform": transform,
            "Substream": num(1),
            "State": state.reshape(-1, 1),
        })

    # ---------- quasi-random point sets ----------
    def point_set(kind):
        def make(it, args):
            if len(args) != 1:
                err(f"{kind}set: {kind}set(d) یک ورودی می‌خواهد")
            d = scalar_int(f"{kind}set", args[0], 1)
            if d > 1111:
                err(f"{kind}set: بعد بیش از حد بزرگ است")
            return struct({
                "Dimension": num(d),
                "Skip": num(1000 if kind == "halton" else 0),
                "Leap": num(100 if kind == "halton" else 0),
                "ScrambleMethod": "none",
                "Kind": kind,
            })
        return make

    def as_point_set(name, v):
        if not isinstance(v, StructArray) \
                or "Kind" not in v.fields \
                or v.data[0][0]["Kind"] not in ("sobol", "halton"):
            err(f"{name}: مجموعه‌نقطهٔ sobolset یا haltonset می‌خواهد")
        f = v.data[0][0]
        return f

    _PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41,
               43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]

    def radical_inverse(index, base):
        f = 1.0 / base
        r = 0.0
        i = index
        while i > 0:
            r += f * (i % base)
            i //= base
            f /= base
        return r

    def scramble_points(kind, pts, method):
        """درهم‌سازی رقمی قطعی: هر رقم در مبنای خودش جایگشت
        می‌شود، پس بازه و طبقه‌بندی dyadic/رادیکال حفظ است."""
        if method == "none":
            return pts
        out = np.array(pts, dtype=float)
        for j in range(out.shape[1]):
            base = _PRIMES[j] if kind == "halton" else 2
            if method == "reversehalton":
                # وارون‌کردن ترتیب رقم‌های بسط مبنایی هر نقطه
                scale = base ** 12
                k = np.round(out[:, j] * scale).astype(np.int64)
                rev = np.zeros_like(k)
                tmp = k.copy()
                for _ in range(12):
                    rev = rev * base + tmp % base
                    tmp //= base
                out[:, j] = rev / scale
                continue
            gen = np.random.default_rng(398398 + 1009 * j)
            for pos in range(1, 25):
                perm = gen.permutation(base)
                if np.array_equal(perm, np.arange(base)):
                    continue
                digit = np.floor(out[:, j] * base ** pos) % base
                out[:, j] += (perm[digit.astype(int)] - digit) \
                    / base ** pos
            out[:, j] = np.clip(out[:, j], 0.0,
                                np.nextafter(1.0, 0.0))
        return out

    def net(it, args):
        if len(args) != 2:
            err("net: net(p,n) دو ورودی می‌خواهد")
        f = as_point_set("net", args[0])
        n = scalar_int("net", args[1], 0)
        d = int(float(np.asarray(f["Dimension"]).ravel()[0]))
        skip = int(float(np.asarray(f["Skip"]).ravel()[0]))
        leap = int(float(np.asarray(f["Leap"]).ravel()[0]))
        if skip < 0 or leap < 0:
            err("net: Skip و Leap نامنفی‌اند")
        if n == 0:
            return np.zeros((0, d))
        last = skip + 1 + (n - 1) * (leap + 1)
        if last > 2 ** 22:
            err("net: شمار نقاط بیش از حد بزرگ است")
        if f["Kind"] == "halton":
            if d > len(_PRIMES):
                err("net: بعد هالتون بیش از حد بزرگ است")
            idx = skip + 1 + np.arange(n) * (leap + 1)
            pts = np.array([[radical_inverse(int(i), _PRIMES[j])
                             for j in range(d)] for i in idx])
        else:
            from scipy.stats.qmc import Sobol
            m = int(math.ceil(math.log2(last))) if last > 1 else 0
            pts = Sobol(d, scramble=False).random_base2(m)
            pts = pts[skip:skip + n * (leap + 1):leap + 1]
        method = str(f["ScrambleMethod"]).lower()
        return scramble_points(f["Kind"], pts, method)

    def scramble(it, args):
        if len(args) != 2:
            err("scramble: scramble(p,method) دو ورودی می‌خواهد")
        f = dict(as_point_set("scramble", args[0]))
        method = text_of(args[1])
        allowed = ("matousekaffineowen", "rr2") \
            if f["Kind"] == "sobol" else ("rr2", "reversehalton")
        if method is None or method.lower() not in allowed:
            err("scramble: روش برای این مجموعه مستند نیست")
        canon = {"matousekaffineowen": "MatousekAffineOwen",
                 "rr2": "RR2",
                 "reversehalton": "ReverseHalton"}[method.lower()]
        f["ScrambleMethod"] = canon
        return struct(f)

    # ---------- lhsnorm ----------
    def lhsnorm(it, args):
        if len(args) < 3:
            err("lhsnorm: lhsnorm(mu,sigma,n) می‌خواهد")
        mu = np.asarray(H["as_array"](args[0]), dtype=float)
        sigma = np.asarray(H["as_array"](args[1]), dtype=float)
        if mu.ndim != 2 or 1 not in mu.shape:
            err("lhsnorm: mu بردار است")
        mu = mu.ravel()
        d = mu.size
        if sigma.shape != (d, d):
            err("lhsnorm: sigma ماتریس d در d است")
        if not np.allclose(sigma, sigma.T, atol=1e-10):
            err("lhsnorm: sigma متقارن است")
        n = scalar_int("lhsnorm", args[2], 1)
        opts = name_values("lhsnorm", args[3:], {"smooth"})
        smooth = True
        if "smooth" in opts:
            t = text_of(opts["smooth"])
            if t is None or t.lower() not in ("on", "off"):
                err("lhsnorm: 'smooth' یا 'on' است یا 'off'")
            smooth = t.lower() == "on"
        try:
            chol = np.linalg.cholesky(sigma)
        except np.linalg.LinAlgError:
            err("lhsnorm: sigma معین مثبت نیست")
        rng = it._rng
        # نمونهٔ لاتین یکنواخت، سپس وارون نرمال، سپس همبستگی
        u = np.empty((n, d))
        for j in range(d):
            perm = rng.permutation(n)
            jitter = rng.random(n) if smooth else np.full(n, 0.5)
            u[:, j] = (perm + jitter) / n
        from scipy.stats import norm as _norm
        z = _norm.ppf(np.clip(u, 1e-12, 1 - 1e-12))
        # همبستگی هدف با سفیدکردن نمونه و اعمال چولسکی کوواریانس
        if d > 1 and n > d:
            zc = z - z.mean(axis=0)
            cz = np.cov(zc, rowvar=False)
            try:
                white = np.linalg.solve(
                    np.linalg.cholesky(cz), zc.T).T
                z = white * np.sqrt(n / (n - 1.0))
            except np.linalg.LinAlgError:
                pass
        return mu + z @ chol.T

    S = {}

    def add(name, fn, help_text, arity):
        S[name] = (fn, help_text, arity, cat)

    add("RandStream", rand_stream,
        "s = RandStream(type) یا RandStream(type,'Seed',seed,"
        "'NumStreams',n,'StreamIndex',i,'Antithetic',tf,"
        "'FullPrecision',tf,'NormalTransform',t) — جریان تصادفی "
        "با ویژگی‌های Type و Seed و State و NumStreams و "
        "StreamIndex.\nمثال: s = RandStream('mt19937ar','Seed',1)",
        (-1, 1))
    add("sobolset", point_set("sobol"),
        "p = sobolset(d) — مجموعه‌نقطهٔ شبه‌تصادفی سوبول "
        "dبعدی با Skip=0 و Leap=0؛ نقاط با net(p,n).\n"
        "مثال: X = net(sobolset(2),8)",
        (1, 1))
    add("haltonset", point_set("halton"),
        "p = haltonset(d) — مجموعه‌نقطهٔ شبه‌تصادفی هالتون "
        "dبعدی با Skip=1000 و Leap=100 پیش‌فرض؛ نقاط با "
        "net(p,n).\nمثال: X = net(haltonset(2),8)",
        (1, 1))
    add("net", net,
        "X = net(p,n) — n نقطهٔ نخست مجموعهٔ sobolset یا "
        "haltonset با Skip و Leap آن، در [0,1).\n"
        "مثال: X = net(sobolset(2),4)",
        (2, 1))
    add("scramble", scramble,
        "q = scramble(p,method) — درهم‌سازی مجموعه‌نقطه: "
        "برای سوبول 'MatousekAffineOwen' یا 'RR2' و برای "
        "هالتون 'RR2' یا 'ReverseHalton'.\n"
        "مثال: q = scramble(sobolset(2),'RR2')",
        (2, 1))
    add("lhsnorm", lhsnorm,
        "X = lhsnorm(mu,sigma,n) — نمونهٔ هایپرکیوب لاتین "
        "nتایی از نرمال چندمتغیره با میانگین mu و کوواریانس "
        "sigma؛ 'smooth','off' نقطهٔ میانی هر طبقه را "
        "می‌گیرد.\nمثال: X = lhsnorm([0 0],[1 0.5;0.5 1],100)",
        (-1, 1))
    return S
