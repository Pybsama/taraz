"""Plan-2 step 257 (Lane 1): the missing validation family.

mustBeUnderlyingType, mustBeNonzeroLengthText, mustBeFile,
mustBeFolder and validatestring were entirely undefined in
Taraz (coordinator verified missing from mr.BUILTINS at 2767
builtins; re-verified before this step), although the rest
of the mustBe* family exists as standalone builtins
(ext_phase616_arguments2: same semantics -- Persian
EvalError on failure, empty-array return for the validators
MATLAB documents as returning nothing).  The MathWorks
reference pages (R2026b) are implemented exactly:

- matchedStr = validatestring(str, validStrings[, argIdx |
  funcName[, varName[, argIdx]]]): unambiguous
  case-insensitive partial (leading-character) matching,
  returning the full matched text -- a string scalar if
  validStrings is a string array, a character vector if it
  is a cellstr (the page's output rule; str's own type does
  not decide).  Documented examples kept as witness values:
  ["wind","wonder","when"] with "wind" -> "wind" and "WON"
  -> "wonder"; ["showcase","show up","showtimes"] with
  "show" errors (multiple partial matches, none a substring
  of another); ["righteously","right","righteous"] with
  "rig" -> "right" (multiple partial matches where each is
  a substring of another return the shortest match, which
  also makes an exact match win); the ball/barn/bell table
  (exact ball, partial balloon, shortest ballo, ambiguous
  balloon/ballet, no match barn/bell); findArea's
  validatestring(shape, {'square','rectangle','triangle'}, 1)
  with 'Rect' -> 'rectangle' and 'octagon' an error, and
  validatestring(units, {'cm','m','in','ft','yds'},
  mfilename, 'units', 4) with 'mi' an error.  Empty
  funcName/varName ('' or <missing>) are ignored, as
  documented; argIdx must be a positive integer.  Error
  messages carry the documented content: the expected
  values, the input, and the position/variable name when
  given.
- mustBeUnderlyingType(value, typenames): typenames is a
  character vector, string scalar, string array or cellstr
  (multiple types since R2024a); throws unless the
  underlying type (underlyingType) is one of them; returns
  nothing.  Documented examples: a distributed single
  array against "double" throws ("Value must have one of
  these underlying data types: 'double'"), against
  ["double","single"] passes for both single and double
  data -- Taraz has no distributed arrays, so gpuArray,
  the other documented underlying-type container, carries
  that example; a cell array {1,2,3} against "double"
  throws because containers (cell, table) are identified
  by container class, not contents, and against "cell"
  passes; magic(4) against "single" is the page's input
  example and throws.  Classification mirrors mr.py's
  _class_name -- the arguments-block mustBeA classification,
  dtype-aware (single/int32/uint8/logical name themselves)
  -- replicated here by type name and dtype because
  _class_name is not exported to extensions; the standalone
  phase-616 kind_of is dtype-blind (single counts as
  double) and would falsify this function's documented
  purpose, so it is not reused.  gpuArray/tall report the
  underlying type of their data, sparse its dtype class,
  and a classdef object the built-in root of its superclass
  chain when it has one, else its own qualified name.
  Abstract names ('numeric', 'float') are not underlying
  types and never match, as in MATLAB.
- mustBeNonzeroLengthText(value): throws if value is not
  text (string array, character array or cellstr) or any
  element has zero length (a <missing> element has no
  characters); returns nothing.  Documented: txt = ""
  throws ("Value must be text with one or more
  characters"); 'foo' passes.
- mustBeFile(path): path is a string scalar or character
  vector; throws unless it refers to an existing file
  (isfile); returns nothing.  Documented: a folder path
  throws ("These files do not exist: ...").
- mustBeFolder(path): path is a string scalar, character
  vector, string array or cellstr; throws unless every
  element refers to an existing folder (isfolder); returns
  nothing.  Documented: a file path ('myFunct.m') throws.

Catalogued rejected, never approximated:
- arguments-block use ({mustBeFile}, {mustBeFolder},
  {mustBeNonzeroLengthText}, {mustBeUnderlyingType(x,...)}):
  mr.py's _run_validator is a hardcoded list, not a generic
  mechanism, and rejects unknown mustBe* validators there
  ("اعتبارسنج mustBeFile شناخته نیست", verified live).
  These five therefore work as standalone functions only
  until an mr.py lane admits them to that list; the guard
  pins the rejection so it cannot silently change meaning.
- validatestring with empty str: undocumented (a zero-length
  prefix matches everything); rejected with an error
  instead of guessing a shortest-match reading.
- mustBeFile with a string array / cellstr of several
  paths: its page documents a single path, unlike
  mustBeFolder whose page documents several, so arrays are
  rejected by name rather than silently generalised.
- distributed arrays as mustBeUnderlyingType containers:
  Taraz has none; gpuArray/tall/sparse carry the container
  semantics that exist here.

Witness: test_compat257.py -- 14 of 17 guard tests red
before (undefined-function errors and the exist check; the
ambiguous-match, error-only and rejection tests passed
vacuously), green after; reference values are the MathWorks
pages' own examples.  Builtins +5.
"""

import os


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CAT = "تابع"

    def fail(fname, what):
        raise EvalError(f"{fname}: ورودی باید {what} باشد")

    def text_items(v):
        """Flat texts of char / string array / cellstr, else
        None.  Missing strings stay None (mr.py _text_items
        semantics, replicated: it is not exported)."""
        if isinstance(v, str):
            return [v]
        t = type(v).__name__
        if t == "StringArray":
            return [x for row in v.data for x in row]
        if t == "CellArray":
            out = []
            for row in v.data:
                for x in row:
                    tx = text_of(x)
                    if tx is None:
                        return None
                    out.append(tx)
            return out
        return None

    # ---- underlying-type classification ---------------------
    # mr.py _class_name semantics (dtype-aware), by type name
    # because the helper is not exported to extensions.
    _CONTAINERS = {
        "str": "char", "StringArray": "string",
        "CellArray": "cell", "StructArray": "struct",
        "FunctionHandle": "function_handle",
        "CategoricalArray": "categorical",
        "DateTimeArray": "datetime",
        "DurationArray": "duration",
        "CalendarDurationArray": "calendarDuration",
        "MapObject": "containers.Map",
        "DictionaryObject": "dictionary",
        "CleanupObject": "onCleanup",
        "DatastoreObject": None,   # kind attribute, below
        "InterpolantObject": None,  # kind + 'Interpolant'
        "ChebfunObject": "chebfun",
    }
    _BUILTIN_ROOTS = {
        "double", "single", "int8", "int16", "int32", "int64",
        "uint8", "uint16", "uint32", "uint64", "logical",
        "char", "string", "cell", "struct", "table",
        "timetable", "datetime", "duration",
        "calendarDuration", "categorical", "function_handle",
    }

    def dtype_class(dtype):
        if dtype == bool:
            return "logical"
        if dtype.kind in "iu":
            return dtype.name
        if dtype.kind == "f":
            return "single" if dtype.itemsize == 4 else "double"
        if dtype.kind == "c":
            return "single" if dtype.itemsize == 8 else "double"
        return "double"

    def underlying_of(v):
        t = type(v).__name__
        if t == "ndarray":
            return dtype_class(v.dtype)
        if t == "SparseArray":
            return dtype_class(v.dtype)
        if t == "GpuArray":
            return underlying_of(v.data)
        if t == "TallArray":
            return underlying_of(v.source)
        if t == "TableArray":
            return "timetable" if v.is_timetable else "table"
        if t == "UIObject":
            return "matlab.ui.Figure" if v.kind == "uifigure" \
                else "matlab.ui.control." + v.kind[2:].capitalize()
        if t == "DatastoreObject":
            return v.kind
        if t == "InterpolantObject":
            return v.kind + "Interpolant"
        if t == "ClassObject":
            cls = v.cls
            while cls is not None:
                if cls.name in _BUILTIN_ROOTS:
                    return cls.name
                cls = cls.super_def
            return v.cls.qualified_name
        if t in _CONTAINERS:
            return _CONTAINERS[t]
        if isinstance(v, str):
            return "char"
        return t

    def must_be_underlying_type(it, a):
        if len(a) != 2:
            raise EvalError(
                "mustBeUnderlyingType دو ورودی می‌خواهد: "
                "mustBeUnderlyingType(value, typenames)")
        names = text_items(a[1])
        if names is None or not names or \
                any(n is None or n == "" for n in names):
            raise EvalError(
                "mustBeUnderlyingType: typenames نام نوع است "
                "(char یا string یا string array یا cellstr)، "
                "مثل 'double' یا [\"double\",\"single\"]")
        mine = underlying_of(a[0])
        if mine not in names:
            raise EvalError(
                "mustBeUnderlyingType: مقدار باید یکی از این "
                "نوع‌های زیرین باشد: "
                + "، ".join(f"'{n}'" for n in names)
                + f"؛ نوع زیرین آن '{mine}' است")
        return H["empty_array"]()

    # ---- mustBeNonzeroLengthText ----------------------------
    def must_be_nonzero_length_text(it, a):
        if len(a) != 1:
            raise EvalError(
                "mustBeNonzeroLengthText یک ورودی می‌خواهد: "
                "mustBeNonzeroLengthText(value)")
        items = text_items(a[0])
        if items is None or any(x is None or len(x) == 0
                                 for x in items):
            fail("mustBeNonzeroLengthText",
                 "متن با دست‌کم یک نویسه در هر عنصر "
                 "(char یا string یا cellstr)")
        return H["empty_array"]()

    # ---- mustBeFile / mustBeFolder --------------------------
    def must_be_file(it, a):
        if len(a) != 1:
            raise EvalError(
                "mustBeFile یک ورودی می‌خواهد: mustBeFile(path)")
        path = text_of(a[0])
        if path is None:
            raise EvalError(
                "mustBeFile: path یک مسیر است (string اسکالر یا "
                "char)؛ آرایهٔ چندمسیره مستند نیست")
        if not os.path.isfile(path):
            raise EvalError(
                f"mustBeFile: این فایل وجود ندارد: '{path}'")
        return H["empty_array"]()

    def must_be_folder(it, a):
        if len(a) != 1:
            raise EvalError(
                "mustBeFolder یک ورودی می‌خواهد: "
                "mustBeFolder(path)")
        items = text_items(a[0])
        if items is None:
            raise EvalError(
                "mustBeFolder: path مسیر پوشه است (string "
                "اسکالر یا char یا string array یا cellstr)")
        missing = [x for x in items
                   if x is None or not os.path.isdir(x)]
        if missing:
            raise EvalError(
                "mustBeFolder: این پوشه‌ها وجود ندارند: "
                + "، ".join(f"'{x}'" for x in missing))
        return H["empty_array"]()

    # ---- validatestring -------------------------------------
    def validatestring(it, a):
        if not 2 <= len(a) <= 5:
            raise EvalError(
                "validatestring دو تا پنج ورودی می‌خواهد: "
                "validatestring(str, validStrings[, argIdx | "
                "funcName[, varName[, argIdx]]])")
        s = text_of(a[0])
        if s is None:
            raise EvalError(
                "validatestring: str متن اسکالر است "
                "(string اسکالر یا char)")
        if s == "":
            raise EvalError(
                "validatestring: str تهی پذیرفته نیست؛ "
                "پیشوند تهی با همه‌چیز جور است و سند تکلیفش "
                "را روشن نکرده است")
        valid = a[1]
        as_string = type(valid).__name__ == "StringArray"
        options = text_items(valid)
        if options is None or not options or \
                any(x is None for x in options) or \
                not (as_string
                     or type(valid).__name__ == "CellArray"):
            raise EvalError(
                "validatestring: validStrings آرایهٔ string یا "
                "cellstr است، مثل [\"wind\",\"wonder\"] یا "
                "{'square','rectangle'}")
        # optional argIdx | funcName[, varName[, argIdx]];
        # '' / <missing> funcName and varName are ignored
        func_name = var_name = None
        arg_idx = None
        rest = list(a[2:])

        def take_index(v):
            arr = v if type(v).__name__ == "ndarray" else None
            if arr is None or arr.size != 1 or \
                    np.iscomplexobj(arr):
                raise EvalError(
                    "validatestring: argIdx عدد صحیح مثبت است")
            n = float(arr.ravel()[0])
            if n != int(n) or n < 1:
                raise EvalError(
                    "validatestring: argIdx عدد صحیح مثبت است")
            return int(n)

        if rest and type(rest[0]).__name__ == "ndarray":
            if len(rest) != 1:
                raise EvalError(
                    "validatestring: پس از argIdx ورودی دیگری "
                    "نمی‌آید")
            arg_idx = take_index(rest[0])
        elif rest:
            func_name = text_of(rest[0]) or None
            if text_of(rest[0]) is None and not (
                    type(rest[0]).__name__ == "StringArray"
                    and rest[0].size == 1
                    and rest[0].data[0][0] is None):
                raise EvalError(
                    "validatestring: funcName متن اسکالر است")
            if len(rest) >= 2:
                var_name = text_of(rest[1]) or None
                if text_of(rest[1]) is None and not (
                        type(rest[1]).__name__ == "StringArray"
                        and rest[1].size == 1
                        and rest[1].data[0][0] is None):
                    raise EvalError(
                        "validatestring: varName متن اسکالر است")
            if len(rest) >= 3:
                arg_idx = take_index(rest[2])

        low = s.lower()
        matches = [x for x in options
                   if x.lower().startswith(low)]
        where = ""
        if arg_idx is not None:
            where = f" شمارهٔ {arg_idx}"
            if var_name:
                where += f" ({var_name})"
        elif var_name:
            where = f" ({var_name})"
        expected = "، ".join(f"'{x}'" for x in options)
        if not matches:
            raise EvalError(
                f"validatestring: ورودی{where} باید یکی از این "
                f"مقادیر باشد: {expected}؛ ورودی '{s}' با هیچ‌یک "
                "جور نشد")
        shortest = min(matches, key=len)
        if not all(x.lower().startswith(shortest.lower())
                   for x in matches):
            raise EvalError(
                f"validatestring: ورودی{where} باید یکی از این "
                f"مقادیر باشد: {expected}؛ ورودی '{s}' با بیش از "
                "یک مقدار معتبر جور شد")
        if as_string:
            return StringArray([[shortest]])
        return shortest

    return {
        "mustBeUnderlyingType": (
            must_be_underlying_type,
            "mustBeUnderlyingType(value, typenames)\n"
            "اگر نوع زیرین value یکی از typenames نباشد خطا "
            "می‌دهد؛ typenames char یا string یا string array یا "
            "cellstr است و چند نوع از R2024a پذیرفته است. "
            "کانتینرها (cell و table) با کلاس کانتینر شناخته "
            "می‌شوند نه محتوا، و gpuArray با نوع داده‌اش.\n"
            "مثال: mustBeUnderlyingType(gpuArray(single(1:10)), "
            "[\"double\",\"single\"])",
            (2, 0), CAT),
        "mustBeNonzeroLengthText": (
            must_be_nonzero_length_text,
            "mustBeNonzeroLengthText(value)\n"
            "اگر value متن نباشد (char یا string یا cellstr) یا "
            "عنصری از آن تهی باشد خطا می‌دهد.\n"
            "مثال: mustBeNonzeroLengthText('foo')",
            (1, 0), CAT),
        "mustBeFile": (
            must_be_file,
            "mustBeFile(path)\n"
            "اگر path (string اسکالر یا char) به فایل موجودی "
            "اشاره نکند خطا می‌دهد.\n"
            "مثال: mustBeFile('mr.py')",
            (1, 0), CAT),
        "mustBeFolder": (
            must_be_folder,
            "mustBeFolder(path)\n"
            "اگر هر عنصر path (string اسکالر یا char یا string "
            "array یا cellstr) به پوشهٔ موجودی اشاره نکند خطا "
            "می‌دهد.\n"
            "مثال: mustBeFolder('.')",
            (1, 0), CAT),
        "validatestring": (
            validatestring,
            "validatestring(str, validStrings[, argIdx | "
            "funcName[, varName[, argIdx]]])\n"
            "تطبیق جزئیِ پیشوندی و بی‌حساسیت به بزرگی حروف: اگر "
            "str بی‌ابهام با یکی از validStrings جور شود متن "
            "کامل همان برمی‌گردد (string اگر validStrings آرایهٔ "
            "string باشد، char اگر cellstr باشد)؛ چند تطبیق که "
            "هر یک زیررشتهٔ دیگری باشد کوتاه‌ترین را می‌دهد و "
            "ابهام یا بی‌تطبیقی خطاست.\n"
            "مثال: validatestring('Rect', "
            "{'square','rectangle','triangle'}, 1)",
            (-1, 1), CAT),
    }
