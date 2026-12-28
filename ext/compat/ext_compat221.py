"""Plan-2 step 221 (Lane 1): isnumeric / isfloat /
isinteger / issymmetric / ishermitian / isbanded /
isdiag / istril / istriu / isfile / isfolder /
isvarname / iskeyword / namelengthmax -- all fourteen
were undefined in Taraz (synchronize/retime/withtol and
the dictionary family already exist, so this is*
predicate family was the genuine gap).

Documented semantics followed (MathWorks pages read
2026-12-24):
- isnumeric: true for the numeric classes (integer
  classes, single, double); logical, char, string,
  cell, struct, datetime and the rest are not numeric.
  Inf/NaN arrays are still numeric.
- isfloat: true for single/double.  isinteger: true
  for the integer classes.  The predicates read the
  value dtype, so they stay correct for the typed
  values step 222 (ext_fuzz222) added the same run:
  isinteger(uint8(1)) and isfloat(single(1)) are true,
  sparse/gpuArray follow their underlying dtype.
- issymmetric(A[,'skew'|'nonskew']): A == A.' exactly
  (transpose, no conjugation; no tolerance in MATLAB);
  'skew' tests A == -A.'.  ishermitian is the same with
  the conjugate transpose A'.  A non-square or >2-D
  input is false; a non-numeric input errors by name.
- isbanded(A,lower,upper): no nonzero below the
  -lower diagonal or above the +upper diagonal;
  lower/upper are nonnegative integer scalars; >2-D
  input is false.  isdiag/istril/istriu are the
  documented special cases (0,0), (size(A,1),0),
  (0,size(A,2)).  Sparse inputs are tested on their
  stored nonzeros, never densified.
- isfile/isfolder: true only for an existing file /
  folder at the path as given (relative to the current
  folder; no search-path lookup).  A string array or
  cell array of paths gives a logical array of the
  same size; a missing string element is false.
- isvarname: starts with an English letter, then
  letters/digits/underscores only, at most
  namelengthmax characters, and not a MATLAB keyword.
- iskeyword(s): s is one of the 20 MATLAB keywords;
  iskeyword with no input returns them as a 20x1 cell
  array.  namelengthmax is 63.

Witness: test_compat221.py -- 9 of 10 guard tests red
before (all undefined-function errors; the
error-assertion test passed vacuously), green after;
reference values are the documented MathWorks examples
named in the test docstring.  Builtins 2664 -> 2678
(this lane alone; step 222 added its own names).
"""
import os
import re

_KEYWORDS = (
    "break", "case", "catch", "classdef", "continue",
    "else", "elseif", "end", "for", "function", "global",
    "if", "otherwise", "parfor", "persistent", "return",
    "spmd", "switch", "try", "while",
)
_VARNAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    CAT = "منطقی و ماسک"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def one_arg(name, args):
        if len(args) != 1:
            err(name, f"TF = {name}(A)")
        return args[0]

    # ---------- type predicates ----------
    def _underlying(v):
        """(kind, dtype) for ndarray / sparse / gpuArray,
        else (None, None).  gpuArray is not in the helper
        table, so it is recognised by type name + .data."""
        if type(v) is np.ndarray:
            return "dense", v.dtype
        if isinstance(v, SparseArray):
            return "sparse", v.dtype
        if type(v).__name__ == "GpuArray" \
                and type(getattr(v, "data", None)) \
                is np.ndarray:
            return "gpu", v.data.dtype
        return None, None

    def _is_numeric(v):
        _, dtype = _underlying(v)
        return dtype is not None and dtype != bool \
            and np.issubdtype(dtype, np.number)

    def _is_float(v):
        _, dtype = _underlying(v)
        return dtype is not None and np.issubdtype(
            dtype, np.floating) or (
            dtype is not None and np.issubdtype(
                dtype, np.complexfloating))

    def _is_integer(v):
        _, dtype = _underlying(v)
        return dtype is not None and np.issubdtype(
            dtype, np.integer)

    def _type_predicate(name, fn):
        def run(it, args):
            return H["logical_scalar"](
                fn(one_arg(name, args)))
        return run

    # ---------- matrix predicates ----------
    def _matrix(name, v):
        """('dense', ndarray) | ('sparse', SparseArray);
        >2-D dense returns ('nd', None) -> false."""
        kind, _ = _underlying(v)
        if kind == "sparse":
            return "sparse", v
        if kind in ("dense", "gpu"):
            a = v if kind == "dense" else v.data
            if a.ndim > 2:
                return "nd", None
            return "dense", a
        err(name, "ورودی ماتریس عددی یا منطقی است "
                  "(single/double/logical)")

    def _skew_option(name, args):
        if len(args) == 1:
            return False
        if len(args) != 2:
            err(name, f"TF = {name}(A) یا "
                      f"{name}(A, 'skew')")
        opt = text_of(args[1])
        if opt is None or opt.strip().lower() not in (
                "skew", "nonskew"):
            err(name, "گزینهٔ دوم 'skew' یا 'nonskew' است")
        return opt.strip().lower() == "skew"

    def _symmetry(name, conjugate):
        def run(it, args):
            if not args:
                err(name, f"TF = {name}(A)")
            skew = _skew_option(name, args)
            kind, m = _matrix(name, args[0])
            if kind == "nd":
                return H["logical_scalar"](False)
            if kind == "sparse":
                mat = m.mat
                if mat.shape[0] != mat.shape[1]:
                    return H["logical_scalar"](False)
                t = mat.conj().T if conjugate else mat.T
                diff = mat + t if skew else mat - t
                diff.eliminate_zeros()
                return H["logical_scalar"](diff.nnz == 0)
            if m.shape[0] != m.shape[1]:
                return H["logical_scalar"](False)
            t = m.conj().T if conjugate else m.T
            return H["logical_scalar"](
                bool(np.array_equal(m, -t if skew else t)))
        return run

    def _band_value(name, v, what):
        a = np.asarray(v)
        if a.dtype == bool or a.size != 1 \
                or not np.issubdtype(a.dtype, np.number) \
                or np.iscomplexobj(a):
            err(name, f"{what} عدد صحیح نامنفی اسکالر است")
        x = float(a.ravel()[0])
        if x != int(x) or x < 0 or not np.isfinite(x):
            err(name, f"{what} عدد صحیح نامنفی اسکالر است")
        return int(x)

    def _banded(name, m_kind, m, lower, upper):
        if m_kind == "nd":
            return False
        if m_kind == "sparse":
            coo = m.mat.tocoo()
            if coo.nnz == 0:
                return True
            d = coo.col.astype(np.int64) \
                - coo.row.astype(np.int64)
            return bool(np.all((d >= -lower)
                               & (d <= upper)))
        if m.size == 0:
            return True
        rows, cols = np.nonzero(m)
        if rows.size == 0:
            return True
        d = cols.astype(np.int64) - rows.astype(np.int64)
        return bool(np.all((d >= -lower) & (d <= upper)))

    def isbanded(it, args):
        if len(args) != 3:
            err("isbanded",
                "TF = isbanded(A, lower, upper)")
        lower = _band_value("isbanded", args[1], "lower")
        upper = _band_value("isbanded", args[2], "upper")
        kind, m = _matrix("isbanded", args[0])
        return H["logical_scalar"](
            _banded("isbanded", kind, m, lower, upper))

    def _band_case(name, lower_fn, upper_fn):
        def run(it, args):
            kind, m = _matrix(name, one_arg(name, args))
            if kind == "nd":
                return H["logical_scalar"](False)
            shape = m.shape if kind == "sparse" \
                else m.shape
            return H["logical_scalar"](_banded(
                name, kind, m,
                lower_fn(shape), upper_fn(shape)))
        return run

    # ---------- text grids (isfile / isfolder / names) ----------
    def _text_grid(name, v):
        """(grid, shape) of str/None; char is 1x1."""
        if isinstance(v, str):
            return [[v]], (1, 1)
        if isinstance(v, StringArray):
            return [list(r) for r in v.data], v.shape
        if isinstance(v, CellArray):
            grid = []
            for row in v.data:
                out = []
                for c in row:
                    t = text_of(c)
                    if t is None and not isinstance(
                            c, StringArray):
                        err(name, "سلول‌ها باید بردار "
                                  "نویسه‌ای یا رشتهٔ "
                                  "اسکالر باشند")
                    out.append(t)
                grid.append(out)
            return grid, v.shape
        err(name, "ورودی بردار نویسه‌ای، رشته یا سلول "
                  "رشته‌ای است")

    def _logical_grid(rows, shape):
        if shape[0] == 0 or shape[1] == 0:
            return np.empty(shape, dtype=bool)
        return np.asarray(rows, dtype=bool)

    def _path_predicate(name, check):
        def run(it, args):
            grid, shape = _text_grid(
                name, one_arg(name, args))
            rows = [[bool(s) and check(s) for s in row]
                    for row in grid]
            return _logical_grid(rows, shape)
        return run

    def _valid_varname(s):
        return bool(s) and len(s) <= 63 \
            and s not in _KEYWORDS \
            and _VARNAME_RE.match(s) is not None

    def isvarname(it, args):
        grid, shape = _text_grid(
            "isvarname", one_arg("isvarname", args))
        rows = [[s is not None and _valid_varname(s)
                 for s in row] for row in grid]
        return _logical_grid(rows, shape)

    def iskeyword(it, args):
        if len(args) == 0:
            return CellArray([[w] for w in _KEYWORDS])
        if len(args) != 1:
            err("iskeyword", "TF = iskeyword(s) یا "
                             "k = iskeyword")
        s = text_of(args[0])
        if s is None:
            err("iskeyword", "ورودی رشتهٔ اسکالر یا بردار "
                             "نویسه‌ای است")
        return H["logical_scalar"](s in _KEYWORDS)

    def namelengthmax(it, args):
        if args:
            err("namelengthmax", "l = namelengthmax")
        return H["scalar"](63.0)

    return {
        "isnumeric": (
            _type_predicate("isnumeric", _is_numeric),
            "TF = isnumeric(A)\nدرست است اگر A از ردهٔ "
            "عددی باشد (double و رده‌های صحیح و single)؛ "
            "logical و char و string و cell و struct و "
            "datetime عددی نیستند. آرایهٔ Inf/NaN همچنان "
            "عددی است.\nمثال: TF = isnumeric(2)",
            (1, 1), CAT),
        "isfloat": (
            _type_predicate("isfloat", _is_float),
            "TF = isfloat(A)\nدرست است اگر A ممیز شناور "
            "باشد (single یا double)؛ در تراز که هنوز "
            "single ندارد، یعنی double (sparse و gpuArray "
            "با زیرین double هم شمرده می‌شوند).\n"
            "مثال: TF = isfloat(2.5)",
            (1, 1), CAT),
        "isinteger": (
            _type_predicate("isinteger", _is_integer),
            "TF = isinteger(A)\nدرست است اگر A از ردهٔ "
            "صحیح باشد (int8 تا uint64)؛ تراز هنوز ردهٔ "
            "صحیح ندارد، پس برای هر مقداری که اکنون "
            "نادرست است.\nمثال: TF = isinteger(2)",
            (1, 1), CAT),
        "issymmetric": (
            _symmetry("issymmetric", conjugate=False),
            "TF = issymmetric(A)  یا  issymmetric(A, "
            "'skew')\nدرست است اگر A مربعی و برابر "
            "ترانهاده‌اش A.' باشد (بی‌مزدوج و بی‌تلرانس)؛ "
            "'skew' برابری با ‎-A.'‎ را می‌سنجد و "
            "'nonskew' پیش‌فرض است. نامربعی نادرست "
            "است.\nمثال: TF = issymmetric([1 2; 2 1])",
            (-1, 1), "جبر خطی"),
        "ishermitian": (
            _symmetry("ishermitian", conjugate=True),
            "TF = ishermitian(A)  یا  ishermitian(A, "
            "'skew')\nدرست است اگر A مربعی و برابر "
            "ترانهادهٔ مزدوجش A' باشد؛ 'skew' برابری با "
            "‎-A'‎ را می‌سنجد. نامربعی نادرست است.\n"
            "مثال: TF = ishermitian([1 2; 2 1])",
            (-1, 1), "جبر خطی"),
        "isbanded": (
            isbanded,
            "TF = isbanded(A, lower, upper)\nدرست است "
            "اگر هیچ عنصر ناصفری زیر قطر ‎-lower‎ یا "
            "بالای قطر ‎+upper‎ نباشد؛ lower و upper عدد "
            "صحیح نامنفی‌اند و ورودی بیش از دوبعدی "
            "نادرست است.\nمثال: TF = isbanded(eye(3), 1, 1)  "
            "% سه‌قطری",
            (3, 1), "جبر خطی"),
        "isdiag": (
            _band_case("isdiag", lambda s: 0, lambda s: 0),
            "TF = isdiag(A)\nدرست است اگر همهٔ عنصرهای "
            "بیرون قطر اصلی صفر باشند؛ بیش از دوبعدی "
            "نادرست است.\nمثال: TF = isdiag(eye(3))",
            (1, 1), "جبر خطی"),
        "istril": (
            _band_case("istril", lambda s: s[0],
                       lambda s: 0),
            "TF = istril(A)\nدرست است اگر همهٔ عنصرهای "
            "بالای قطر اصلی صفر باشند (مثلثی پایینی)؛ "
            "بیش از دوبعدی نادرست است.\n"
            "مثال: TF = istril(tril(magic(5)))",
            (1, 1), "جبر خطی"),
        "istriu": (
            _band_case("istriu", lambda s: 0,
                       lambda s: s[1]),
            "TF = istriu(A)\nدرست است اگر همهٔ عنصرهای "
            "زیر قطر اصلی صفر باشند (مثلثی بالایی)؛ بیش "
            "از دوبعدی نادرست است.\n"
            "مثال: TF = istriu(triu(magic(5)))",
            (1, 1), "جبر خطی"),
        "isfile": (
            _path_predicate("isfile", os.path.isfile),
            "TF = isfile(filename)\nدرست است اگر فایلی با "
            "آن مسیر هست (نسبت به پوشهٔ جاری، بی‌جست‌وجو "
            "در مسیر جست‌وجو)؛ آرایهٔ رشته‌ای یا سلولی "
            "مسیرها آرایهٔ منطقی هم‌اندازه می‌دهد.\n"
            "مثال: TF = isfile('data.txt')",
            (1, 1), CAT),
        "isfolder": (
            _path_predicate("isfolder", os.path.isdir),
            "TF = isfolder(foldername)\nدرست است اگر "
            "پوشه‌ای با آن مسیر هست (نسبت به پوشهٔ جاری)؛ "
            "آرایهٔ رشته‌ای یا سلولی مسیرها آرایهٔ منطقی "
            "هم‌اندازه می‌دهد.\n"
            "مثال: TF = isfolder('data')",
            (1, 1), CAT),
        "isvarname": (
            isvarname,
            "TF = isvarname(s)\nدرست است اگر s نام متغیر "
            "معتبر باشد: آغاز با حرف انگلیسی، سپس فقط "
            "حرف و رقم و زیرخط، حداکثر namelengthmax "
            "نویسه و نه کلیدواژهٔ متلب.\n"
            "مثال: TF = isvarname('lastValue')",
            (1, 1), CAT),
        "iskeyword": (
            iskeyword,
            "TF = iskeyword(s)  یا  k = iskeyword\nبا "
            "ورودی، درست است اگر s کلیدواژهٔ متلب باشد؛ "
            "بی‌ورودی، هر ۲۰ کلیدواژه را در سلول 20x1 "
            "برمی‌گرداند.\nمثال: TF = iskeyword('while')",
            (0, 1), CAT),
        "namelengthmax": (
            namelengthmax,
            "l = namelengthmax\nبیشترین درازای مجاز "
            "شناسهٔ متلب را می‌دهد: 63.\n"
            "مثال: l = namelengthmax",
            (0, 1), CAT),
    }
