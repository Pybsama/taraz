"""Plan-2 step 401 (Lane 1): RNG-family defects D1-D7 of
fuzz398-fa.md (1197/195312 elements mismatched before; the
fuzz398_rng.py harness is the witness).  Each defect checked
against the documented MathWorks contract catalogued there;
no catalogue claim contradicted the docs, so none is rejected.
No new builtin names, no mr.py hook: rand, randn, randi,
randperm and rng are overridden here.

- D1 column-major fill: rand/randn/randi draw the flat stream
  and reshape order='F', so rand(2,3) equals
  reshape(rand(1,6),2,3) under the same seed, ND included.
- D2 datatype/'like': rand/randn take 'single'/'double' or
  'like',p (floating prototype, complexity kept); randi also
  takes the integer classes and an integer prototype, with
  MATLAB cast saturation when the range exceeds the class.
- D3 rng(seed,generator) and rng('shuffle',generator) for the
  eight documented generators.  The 'twister' identity keeps
  Taraz's documented, pinned PCG64 stream (COMPAT-fa.md D05:
  rng(42) values are a published Taraz contract, and NumPy
  MT19937 seeding would not reproduce MATLAB values either);
  the other seven get distinct reproducible NumPy bit
  generators seeded through SeedSequence.  Values match
  Taraz runs, never MATLAB runs, as the help already states.
- D4 settings struct: Type is the documented generator name,
  Seed the recorded seed, State an exact Taraz encoding
  (uint32 column, magic header) of the live bit-generator
  state; every rng form returns the PREVIOUS settings and
  rng(s) restores the exact stream position.  rng('shuffle')
  records the clock seed it used.  A legacy {Type,Seed}
  struct without State reseeds, as before.
- D5 RandStream argument: rand/randn/randi/randperm accept a
  RandStream struct first; the stream advances in place
  (handle semantics: struct assignment aliases in Taraz, so
  the caller's variable sees the new State), independently
  of the global stream.  Antithetic mirrors rand/randn/
  randi; FullPrecision=false draws float32-precision values;
  NormalTransform is accepted and stored (the transform
  algorithm is Taraz's own, as its values already are).
- D6 legacy state: rand('state')/randn('state') return the
  encoded global state and rand('state',s) restores it;
  the scalar rand('seed',k)/rand('state',k) forms keep the
  house behaviour pinned by test_randseed_usersim.
- D7 seed bound: rng seed must satisfy 0 <= seed < 2^32.
"""


def register(H):
    import time

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    SparseArray = H["SparseArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title
    scalar = _mr.scalar
    matlab_shape = _mr._matlab_shape
    rand_size = _mr._rand_size
    size_dim = _mr._size_dim
    scalar_array = _mr._scalar_array

    def entry(name, fn, note):
        help_text = HELP.get(name)
        help_text = help_text + "\n" + note if help_text else note
        return (fn, help_text, ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "آمار و احتمال"))

    def err(msg):
        raise EvalError(msg)

    # ------------------------------------------------ state codec
    # State is a uint32 column: [magic, version, bitgen code,
    # payload words, aux] + payload words (little-endian
    # 32-bit chunks of every integer in the bit-generator
    # state).  aux carries the RandStream substream (0 for
    # the global stream) so a Substream change reinitialises.
    _MAGIC = 401401
    _BITGEN_BY_CODE = {
        1: np.random.PCG64,
        2: np.random.PCG64DXSM,
        3: np.random.MT19937,
        4: np.random.Philox,
        5: np.random.SFC64,
    }
    _CODE_BY_BITGEN = {cls.__name__: code
                       for code, cls in _BITGEN_BY_CODE.items()}

    def _words(value, bits):
        return [(int(value) >> (32 * i)) & 0xFFFFFFFF
                for i in range(bits // 32)]

    def _unwords(words, bits):
        out = 0
        for i in range(bits // 32):
            out |= int(words[i]) << (32 * i)
        return out

    def encode_state(gen, aux=0):
        bg = gen.bit_generator
        name = type(bg).__name__
        code = _CODE_BY_BITGEN.get(name)
        if code is None:
            err(f"rng: مولد {name} حالت قابل ذخیره ندارد")
        st = bg.state
        words = []
        if name in ("PCG64", "PCG64DXSM"):
            words += _words(st["state"]["state"], 128)
            words += _words(st["state"]["inc"], 128)
            words += _words(st["has_uint32"], 32)
            words += _words(st["uinteger"], 32)
        elif name == "MT19937":
            for k in st["state"]["key"]:
                words += _words(k, 32)
            words += _words(st["state"]["pos"], 32)
        elif name == "Philox":
            for k in st["state"]["counter"]:
                words += _words(k, 64)
            for k in st["state"]["key"]:
                words += _words(k, 64)
            for k in st["buffer"]:
                words += _words(k, 64)
            words += _words(st["buffer_pos"], 32)
            words += _words(st["has_uint32"], 32)
            words += _words(st["uinteger"], 32)
        else:  # SFC64
            for k in st["state"]["state"]:
                words += _words(k, 64)
            words += _words(st["has_uint32"], 32)
            words += _words(st["uinteger"], 32)
        header = [_MAGIC, 1, code, len(words), int(aux)]
        return np.array(header + words,
                        dtype=np.uint32).reshape(-1, 1)

    def decode_state(value):
        """(Generator, aux) from an encoded State, else None
        when value is not a Taraz-encoded state at all."""
        if type(value) is not np.ndarray or value.size < 5 \
                or value.dtype.kind not in "iuf":
            return None
        flat = value.ravel(order="F")
        if np.iscomplexobj(value) or \
                not np.all(np.isfinite(flat.astype(float))):
            return None
        head = [float(x) for x in flat[:5]]
        if head[0] != _MAGIC or head[1] != 1:
            return None
        code, nwords, aux = int(head[2]), int(head[3]), int(head[4])
        if code not in _BITGEN_BY_CODE or \
                value.size != 5 + nwords or aux < 0:
            err("rng: ساختار State خراب است؛ "
                "همان ساختار بازگشتی rng را بده")
        words = [int(x) & 0xFFFFFFFF for x in flat[5:]]
        name = _BITGEN_BY_CODE[code].__name__
        bg = _BITGEN_BY_CODE[code](0)
        try:
            if name in ("PCG64", "PCG64DXSM"):
                if nwords != 10:
                    raise ValueError
                bg.state = {
                    "bit_generator": name,
                    "state": {
                        "state": _unwords(words[0:4], 128),
                        "inc": _unwords(words[4:8], 128)},
                    "has_uint32": words[8],
                    "uinteger": words[9]}
            elif name == "MT19937":
                if nwords != 625:
                    raise ValueError
                bg.state = {
                    "bit_generator": name,
                    "state": {
                        "key": np.array(words[:624],
                                        dtype=np.uint32),
                        "pos": words[624]}}
            elif name == "Philox":
                if nwords != 23:
                    raise ValueError
                bg.state = {
                    "bit_generator": name,
                    "state": {
                        "counter": np.array(
                            [_unwords(words[2 * i:2 * i + 2], 64)
                             for i in range(4)], dtype=np.uint64),
                        "key": np.array(
                            [_unwords(words[8 + 2 * i:
                                            10 + 2 * i], 64)
                             for i in range(2)], dtype=np.uint64)},
                    "buffer": np.array(
                        [_unwords(words[12 + 2 * i:
                                        14 + 2 * i], 64)
                         for i in range(4)], dtype=np.uint64),
                    "buffer_pos": words[20],
                    "has_uint32": words[21],
                    "uinteger": words[22]}
            else:  # SFC64
                if nwords != 10:
                    raise ValueError
                bg.state = {
                    "bit_generator": name,
                    "state": {"state": np.array(
                        [_unwords(words[2 * i:2 * i + 2], 64)
                         for i in range(4)], dtype=np.uint64)},
                    "has_uint32": words[8],
                    "uinteger": words[9]}
        except (ValueError, IndexError):
            err("rng: ساختار State خراب است؛ "
                "همان ساختار بازگشتی rng را بده")
        return np.random.Generator(bg), aux

    # ------------------------------------------------ generators
    # canonical rng generator -> (bit generator class or None
    # for the pinned twister stream, entropy code)
    _GENERATORS = {
        "twister": (None, 1),
        "simdtwister": (np.random.MT19937, 2),
        "combrecursive": (np.random.SFC64, 3),
        "multfibonacci": (np.random.PCG64DXSM, 4),
        "philox": (np.random.Philox, 5),
        "threefry": (np.random.SFC64, 6),
        "v5uniform": (np.random.PCG64, 7),
        "v4": (np.random.MT19937, 8),
    }
    _CANON = {
        "twister": "twister",
        "simdtwister": "simdTwister",
        "combrecursive": "combRecursive",
        "multfibonacci": "multFibonacci",
        "philox": "philox",
        "threefry": "threefry",
        "v5uniform": "v5uniform",
        "v4": "v4",
        # legacy Taraz label and the RandStream type name of
        # the twister family both restore as twister
        "taraz-pcg64": "twister",
        "mt19937ar": "twister",
    }

    def make_generator(seed, canon):
        cls, code = _GENERATORS[canon.lower()]
        if cls is None:
            # pinned Taraz stream: default_rng(seed) exactly
            return np.random.default_rng(seed)
        return np.random.Generator(cls(
            np.random.SeedSequence([seed, 401, code])))

    def generator_name(name, value):
        text = text_of(value)
        if text is None or text.strip().lower() not in _CANON \
                or text.strip().lower() in ("taraz-pcg64",
                                            "mt19937ar"):
            err(f"{name}: مولد باید یکی از 'twister' و "
                "'simdTwister' و 'combRecursive' و "
                "'multFibonacci' و 'philox' و 'threefry' و "
                "'v5uniform' و 'v4' باشد")
        return _CANON[text.strip().lower()]

    def check_seed(name, value):
        if type(value) is np.ndarray and value.dtype == bool:
            err(f"{name}: بذر عدد صحیح میان 0 و 2^32-1 است")
        try:
            seed = scalar(value)
        except EvalError:
            err(f"{name}: بذر عدد صحیح میان 0 و 2^32-1 است: "
                f"{name}(42)")
        if isinstance(seed, complex) or \
                not np.isfinite(seed) or seed != int(seed) \
                or seed < 0 or seed >= 2 ** 32:
            err(f"{name}: بذر عدد صحیح میان 0 و 2^32-1 است: "
                f"{name}(42)")
        return int(seed)

    # ------------------------------------------------ global stream
    def current_settings(it):
        seed = getattr(it, "_rng_seed", None)
        return StructArray(["Type", "Seed", "State"], [[{
            "Type": getattr(it, "_rng_type", "twister"),
            "Seed": scalar_array(
                float(seed) if seed is not None
                else float("nan")),
            "State": encode_state(it._rng),
        }]])

    def set_global(it, gen, seed, canon):
        it._rng = gen
        it._rng_seed = seed
        it._rng_type = canon

    def restore_settings(it, v):
        if v.size != 1 or "Type" not in v.fields \
                or "Seed" not in v.fields:
            err("rng: ساختار بازگشتی خود rng را بده: "
                "s = rng; rng(s)")
        if "NumStreams" in v.fields:
            err("rng: ساختار تنظیمات rng می‌خواهد، "
                "نه RandStream")
        fields = v.data[0][0]
        type_text = text_of(fields["Type"])
        if type_text is None or \
                type_text.strip().lower() not in _CANON:
            err("rng: Type ساختار تنظیمات ناشناخته است")
        canon = _CANON[type_text.strip().lower()]
        seed_value = fields["Seed"]
        seed = None
        if type(seed_value) is np.ndarray and \
                seed_value.size == 1 and \
                not np.iscomplexobj(seed_value) and \
                np.isfinite(float(seed_value.ravel()[0])):
            seed = check_seed("rng", seed_value)
        state = fields.get("State")
        if state is not None and type(state) is np.ndarray \
                and state.size:
            decoded = decode_state(state)
            if decoded is None:
                err("rng: State این ساختار حالت تراز نیست؛ "
                    "همان ساختار بازگشتی rng را بده")
            gen, _aux = decoded
            want_cls = _GENERATORS[canon.lower()][0] \
                or np.random.PCG64
            if type(gen.bit_generator) is not want_cls:
                err("rng: State با Type ساختار نمی‌خواند")
            set_global(it, gen, seed, canon)
            return
        if seed is None:
            err("rng: این ساختار بذر ندارد؛ بذر عددی بده: "
                "rng(42)")
        set_global(it, make_generator(seed, canon), seed, canon)

    def rng_builtin(it, a):
        if not a:
            return current_settings(it)
        if len(a) > 2:
            err("rng یک یا دو ورودی می‌گیرد: rng(42) یا "
                "rng(42,'twister')")
        prev = current_settings(it)
        if len(a) == 1 and isinstance(a[0], StructArray):
            restore_settings(it, a[0])
            return prev
        canon = "twister"
        if len(a) == 2:
            canon = generator_name("rng", a[1])
        text = text_of(a[0])
        if text is not None:
            key = text.strip().lower()
            if key == "default":
                if len(a) == 2:
                    err("rng('default') مولد نمی‌گیرد؛ "
                        "rng(0,'twister') همان است")
                set_global(it, make_generator(0, "twister"),
                           0, "twister")
            elif key == "shuffle":
                seed = time.time_ns() % (2 ** 32)
                set_global(it, make_generator(seed, canon),
                           seed, canon)
            else:
                err("rng: 'default' یا 'shuffle' یا بذر عددی: "
                    "rng(42)")
            return prev
        seed = check_seed("rng", a[0])
        set_global(it, make_generator(seed, canon), seed, canon)
        return prev

    # ------------------------------------------------ RandStream
    _STREAM_TYPES = (
        "mt19937ar", "dsfmt19937", "mrg32k3a", "mlfg6331_64",
        "mlfg10937_64", "philox4x32_10", "threefry4x64_20",
        "shr3cong", "swb2712", "mcg16807", "mt2203",
    )
    _STREAM_BITGEN = {
        "dsfmt19937": np.random.MT19937,
        "mrg32k3a": np.random.SFC64,
        "mlfg6331_64": np.random.PCG64DXSM,
        "mlfg10937_64": np.random.PCG64DXSM,
        "philox4x32_10": np.random.Philox,
        "threefry4x64_20": np.random.SFC64,
        "shr3cong": np.random.PCG64,
        "swb2712": np.random.MT19937,
        "mcg16807": np.random.SFC64,
        "mt2203": np.random.MT19937,
    }

    def is_stream(v):
        return isinstance(v, StructArray) and v.size == 1 \
            and {"Type", "Seed", "State", "NumStreams",
                 "StreamIndex"} <= set(v.fields) \
            and (text_of(v.data[0][0]["Type"]) or "").lower() \
            in _STREAM_TYPES

    def stream_field(stream, name, default):
        value = stream.data[0][0].get(name)
        if value is None:
            return default
        return value

    def stream_int(stream, name, default):
        value = stream_field(stream, name, None)
        if value is None:
            return default
        if type(value) is np.ndarray and value.size == 1 \
                and not np.iscomplexobj(value):
            x = float(value.ravel()[0])
            if np.isfinite(x) and x == int(x):
                return int(x)
        err(f"RandStream: {name} عدد صحیح اسکالر است")

    def stream_flag(stream, name, default):
        value = stream_field(stream, name, None)
        if value is None:
            return default
        if type(value) is np.ndarray and value.size == 1:
            return bool(value.ravel()[0])
        err(f"RandStream: {name} مقدار logical اسکالر است")

    def stream_generator(stream):
        """Live generator for a RandStream struct: the encoded
        State when present and the Substream still matches,
        else a fresh stream from Seed/Type/index/substream."""
        fields = stream.data[0][0]
        typ = text_of(fields["Type"]).lower()
        seed = check_seed("RandStream",
                          stream_field(stream, "Seed",
                                       scalar_array(0.0)))
        index = stream_int(stream, "StreamIndex", 1)
        substream = stream_int(stream, "Substream", 1)
        if index < 1 or substream < 1:
            err("RandStream: StreamIndex و Substream "
                "عدد صحیح مثبت‌اند")
        decoded = decode_state(fields.get("State"))
        if decoded is not None and decoded[1] == substream:
            return decoded[0], substream
        if typ == "mt19937ar" and index == 1 \
                and substream == 1:
            # same pinned stream as rng(seed) / 'twister'
            return np.random.default_rng(seed), substream
        cls = _STREAM_BITGEN.get(typ, np.random.PCG64)
        code = _STREAM_TYPES.index(typ) + 1
        gen = np.random.Generator(cls(np.random.SeedSequence(
            [seed, 401, 100 + code, index, substream])))
        return gen, substream

    def stream_store(stream, gen, substream):
        # handle semantics: mutate the caller's struct in place
        stream.data[0][0]["State"] = encode_state(gen, substream)

    # ------------------------------------------------ datatype
    _FLOAT_DTYPES = {"double": np.dtype(np.float64),
                     "single": np.dtype(np.float32)}
    _INT_DTYPES = {name: np.dtype(name) for name in (
        "int8", "int16", "int32", "int64",
        "uint8", "uint16", "uint32", "uint64")}

    def prototype_dtype(name, proto, integer_ok):
        sparse = isinstance(proto, SparseArray)
        arr = proto.mat if sparse else proto
        if sparse:
            arr = np.asarray(arr.todense()) \
                if hasattr(arr, "todense") else np.asarray(arr)
        if type(arr) is not np.ndarray \
                or arr.dtype.kind not in "fiuc":
            err(f"{name}: 'like' نمونهٔ عددی می‌خواهد: "
                f"{name}(2,2,'like',single(1))")
        if arr.dtype.kind in "iu" and not integer_ok:
            err(f"{name}: نمونهٔ 'like' باید single یا "
                "double باشد")
        if arr.dtype.kind == "c" and integer_ok:
            err(f"{name}: نمونهٔ 'like' مختلط نمی‌شود")
        return arr.dtype, sparse

    def parse_datatype(name, args, integer_ok):
        """Strip a trailing datatype or 'like',p; returns
        (remaining args, dtype or None, sparse flag)."""
        args = list(args)
        if not args:
            return args, None, False
        last = text_of(args[-1])
        if last is not None:
            key = last.strip().lower()
            if key in _FLOAT_DTYPES or \
                    (integer_ok and key in _INT_DTYPES):
                return args[:-1], \
                    (_FLOAT_DTYPES.get(key)
                     or _INT_DTYPES[key]), False
            if key == "like":
                err(f"{name}: 'like' نمونه می‌خواهد: "
                    f"{name}(2,2,'like',single(1))")
            # a trailing text that is not a datatype: let the
            # caller's size/range validation name it, unless
            # it sits where only a datatype can sit
            return args, None, False
        if len(args) >= 2:
            prev = text_of(args[-2])
            if prev is not None and prev.strip().lower() == "like":
                dtype, sparse = prototype_dtype(
                    name, args[-1], integer_ok)
                return args[:-2], dtype, sparse
        return args, None, False

    def reject_text_args(name, args):
        for arg in args:
            if text_of(arg) is not None:
                hint = (" یا صورت قدیمی 'seed',k / 'state'"
                        if name in ("rand", "randn") else "")
                err(f"{name}: آرگومان رشته‌ای ناشناخته "
                    f"{text_of(arg)!r}؛ اندازه عددی یا کلاس "
                    f"'single'/'double' یا 'like',p{hint} بده")

    def wrap_sparse(out, sparse):
        if not sparse:
            return out
        if out.ndim > 2:
            err("rand: نمونهٔ sparse چندبعدی نمی‌شود")
        from scipy import sparse as _sp
        return SparseArray(_sp.csc_matrix(out))

    # ------------------------------------------------ rand/randn
    def legacy(it, name, a):
        """rand('seed'/'state'/'twister', ...) forms; returns
        the value, or None when a is not a legacy form."""
        if not a or text_of(a[0]) is None:
            return None
        key = text_of(a[0]).strip().lower()
        if key not in ("seed", "state", "twister"):
            return None
        if len(a) == 1:
            if key == "state":
                return encode_state(it._rng)
            if key == "seed":
                seed = getattr(it, "_rng_seed", None)
                return scalar_array(
                    float(seed) if seed is not None
                    else float("nan"))
            err(f"{name}('twister', k) بذر می‌خواهد")
        if len(a) != 2:
            err(f"{name}('{key}', k) دو ورودی می‌گیرد")
        value = a[1]
        if key == "state" and type(value) is np.ndarray \
                and value.size > 1:
            decoded = decode_state(value)
            if decoded is None:
                err(f"{name}('state', s): s همان بردار "
                    f"بازگشتی {name}('state') است")
            prev = encode_state(it._rng)
            gen, _aux = decoded
            canon = {
                "PCG64": "twister",
                "PCG64DXSM": "multFibonacci",
                "MT19937": "simdTwister",
                "Philox": "philox",
                "SFC64": "combRecursive",
            }[type(gen.bit_generator).__name__]
            set_global(it, gen, None, canon)
            return prev
        # scalar seed: house behaviour, same stream as rng(k)
        if type(value) is np.ndarray and value.dtype == bool:
            err(f"{name}('{key}', k): بذر عدد صحیح نامنفی است")
        try:
            seed = scalar(value)
        except EvalError:
            err(f"{name}('{key}', k): بذر عدد صحیح نامنفی است")
        if isinstance(seed, complex) or \
                not np.isfinite(seed) or seed != int(seed) \
                or seed < 0:
            err(f"{name}('{key}', k): بذر عدد صحیح نامنفی است")
        prev_state = encode_state(it._rng)
        set_global(it, np.random.default_rng(int(seed)),
                   int(seed), "twister")
        return prev_state if key == "twister" \
            else scalar_array(float(seed))

    def draw_uniform(gen, count, dtype, antithetic, full):
        if dtype == np.dtype(np.float32):
            out = gen.random(count, dtype=np.float32)
        elif not full:
            out = gen.random(count, dtype=np.float32) \
                .astype(np.float64)
        else:
            out = gen.random(count)
        if antithetic:
            out = (1.0 - out).astype(out.dtype, copy=False)
        return out

    def draw_normal(gen, count, dtype, antithetic):
        if dtype == np.dtype(np.float32):
            out = gen.standard_normal(count, dtype=np.float32)
        else:
            out = gen.standard_normal(count)
        if antithetic:
            out = -out
        return out

    def make_rand(name):
        def run(it, a):
            args = list(a)
            stream = None
            if args and is_stream(args[0]):
                stream, args = args[0], args[1:]
            elif args and isinstance(args[0], StructArray):
                err(f"{name}: ورودی نخست اندازه یا جریان "
                    "RandStream است")
            if stream is None:
                got = legacy(it, name, args)
                if got is not None:
                    return got
            args, dtype, sparse = parse_datatype(
                name, args, integer_ok=False)
            reject_text_args(name, args)
            shape = matlab_shape(rand_size(name, args))
            count = 1
            for d in shape:
                count *= d
            if stream is not None:
                gen, substream = stream_generator(stream)
                antithetic = stream_flag(
                    stream, "Antithetic", False)
                full = stream_flag(
                    stream, "FullPrecision", True)
            else:
                gen, substream = it._rng, None
                antithetic, full = False, True
            base = dtype
            complex_out = base is not None and base.kind == "c"
            if complex_out:
                base = np.dtype(np.float32) \
                    if base == np.dtype(np.complex64) \
                    else np.dtype(np.float64)
            if name == "rand":
                flat = draw_uniform(gen, count, base,
                                    antithetic, full)
                if complex_out:
                    imag = draw_uniform(gen, count, base,
                                        antithetic, full)
                    flat = flat.astype(
                        np.complex64 if base == np.float32
                        else np.complex128) + 1j * imag
            else:
                flat = draw_normal(gen, count, base, antithetic)
                if complex_out:
                    imag = draw_normal(gen, count, base,
                                       antithetic)
                    flat = flat.astype(
                        np.complex64 if base == np.float32
                        else np.complex128) + 1j * imag
            if stream is not None:
                stream_store(stream, gen, substream)
            return wrap_sparse(
                flat.reshape(shape, order="F"), sparse)
        return run

    # ------------------------------------------------ randi
    def randi_range(a):
        if not a:
            err("randi حد بالا می‌خواهد: randi(6) یا "
                "randi([1 6], 2, 3)")
        v = a[0]
        if type(v) is not np.ndarray:
            # numeric view for sparse/gpu-like values, else error
            try:
                v = _mr._numeric_arg("randi", v)
            except EvalError:
                err("randi: imax یا [imin imax] بده")
            if isinstance(v, str):
                err("randi: imax یا [imin imax] بده")
        if v.dtype == bool or np.iscomplexobj(v):
            err("randi: کران‌ها عدد صحیح‌اند")
        if v.size == 1:
            lo, hi = 1, v.ravel()[0]
        elif v.size == 2 and min(v.shape) == 1:
            lo, hi = v.ravel(order="F")
        else:
            err("randi: imax یا [imin imax] بده")
        out = []
        for x in (lo, hi):
            if v.dtype.kind in "iu":
                out.append(int(x))
            else:
                if not np.isfinite(x) or float(x) != int(float(x)):
                    err("randi: کران‌ها عدد صحیح‌اند")
                out.append(int(float(x)))
        lo, hi = out
        if hi < lo:
            err("randi: کران بالا از پایین کوچک‌تر است")
        if hi - lo >= 2 ** 64:
            err("randi: بازه بیش از حد پهن است")
        return lo, hi

    def randi_builtin(it, a):
        args = list(a)
        stream = None
        if args and is_stream(args[0]):
            stream, args = args[0], args[1:]
        elif args and isinstance(args[0], StructArray):
            err("randi: ورودی نخست حد بالا یا جریان "
                "RandStream است")
        lo, hi = randi_range(args)
        rest, dtype, sparse = parse_datatype(
            "randi", args[1:], integer_ok=True)
        reject_text_args("randi", rest)
        shape = matlab_shape(rand_size("randi", rest))
        count = 1
        for d in shape:
            count *= d
        if stream is not None:
            gen, substream = stream_generator(stream)
            antithetic = stream_flag(stream, "Antithetic", False)
        else:
            gen, substream, antithetic = it._rng, None, False
        width = hi - lo + 1
        if width <= 2 ** 63:
            flat = gen.integers(lo, hi + 1, size=count,
                                dtype=np.int64)
            if antithetic:
                flat = (lo + hi) - flat
        else:
            flat = gen.integers(0, width, size=count,
                                dtype=np.uint64)
            if antithetic:
                flat = (np.uint64(width - 1) - flat)
            flat = flat.astype(object) + lo
        if stream is not None:
            stream_store(stream, gen, substream)
        if dtype is None:
            out = flat.astype(np.float64)
        elif dtype.kind == "f":
            out = flat.astype(dtype)
        else:
            info = np.iinfo(dtype)
            out = np.clip(flat.astype(object),
                          info.min, info.max).astype(dtype)
        return wrap_sparse(out.reshape(shape, order="F"), sparse)

    # ------------------------------------------------ randperm
    def randperm_builtin(it, a):
        args = list(a)
        stream = None
        if args and is_stream(args[0]):
            stream, args = args[0], args[1:]
        elif args and isinstance(args[0], StructArray):
            err("randperm: ورودی نخست n یا جریان "
                "RandStream است")
        if len(args) not in (1, 2):
            err("randperm یک یا دو ورودی می‌خواهد: "
                "randperm(n) یا randperm(n, k)")
        reject_text_args("randperm", args)
        for arg in args:
            if type(arg) is np.ndarray and arg.dtype == bool:
                err("randperm: n عدد صحیح نامنفی است")
        n = size_dim("randperm", scalar(args[0]))
        k = n
        if len(args) == 2:
            k = size_dim("randperm", scalar(args[1]))
            if k > n:
                err("randperm: k از n بزرگ‌تر نمی‌شود")
        if stream is not None:
            gen, substream = stream_generator(stream)
        else:
            gen, substream = it._rng, None
        out = (gen.permutation(n)[:k] + 1).astype(float) \
            .reshape(1, -1)
        if stream is not None:
            stream_store(stream, gen, substream)
        return out

    return {
        "rng": entry(
            "rng", rng_builtin,
            "rng(seed,generator) برای هشت مولد مستند و "
            "rng('shuffle',generator) نیز هست؛ بذر کمتر از "
            "2^32 است. هر صورت تنظیمات پیشین را با Type و "
            "Seed و State برمی‌گرداند و rng(s) جای دقیق "
            "جریان را بازمی‌گرداند؛ rng('shuffle') بذر "
            "ساعتی‌اش را ثبت می‌کند. Type نام مولد مستند "
            "است و جریان زیرین تراز است، نه مقدار متلب."),
        "rand": entry(
            "rand", make_rand("rand"),
            "آرایه ستون‌محور از جریان پر می‌شود: rand(2,3) "
            "با بذر یکسان برابر reshape(rand(1,6),2,3) است. "
            "کلاس با 'single'/'double' یا 'like',p و جریان "
            "با rand(s,...) برای RandStream می‌آید؛ "
            "rand('state') بردار حالت را می‌دهد و "
            "rand('state',s) آن را بازمی‌گرداند."),
        "randn": entry(
            "randn", make_rand("randn"),
            "آرایه ستون‌محور از جریان پر می‌شود. کلاس با "
            "'single'/'double' یا 'like',p و جریان با "
            "randn(s,...) برای RandStream می‌آید؛ "
            "randn('state') بردار حالت را می‌دهد."),
        "randi": entry(
            "randi", randi_builtin,
            "آرایه ستون‌محور از جریان پر می‌شود. کلاس با "
            "'single'/'double' و کلاس‌های صحیح یا 'like',p "
            "و جریان با randi(s,...) برای RandStream "
            "می‌آید."),
        "randperm": entry(
            "randperm", randperm_builtin,
            "جریان RandStream نیز می‌گیرد: randperm(s,n) و "
            "randperm(s,n,k)."),
    }
