"""Plan-2 step 222 (Lane 2): logical / bitwise /
integer-class differential fuzz.  The bit functions
(bitand/bitor/bitxor/bitshift/bitcmp/bitget/bitset,
assumedtype included), the logical family (and/or/xor/
not/logical/true/false, & | ~) and all/any ordinary
forms are core builtins in mr.py and exact under the
fuzz (0 mismatches on every seed).  Absent entirely
(every call died with "undefined function") were the
class conversions uint8/uint16/uint32/uint64/int8/
int16/int32/int64/single, cast, intmin, the predicates
swapbytes and typecast (isnumeric/isinteger/
isfloat landed the same run in ext_compat221, step
221, and are registered there -- one owner only);
those are registered here.  Semantics follow the
MathWorks contract (pages read 2026-12-24):

- Integer conversion rounds to nearest (ties away from
  zero), saturates at the class range, maps NaN to 0
  and Inf/-Inf to the class extremes; char converts by
  code point, logical by 0/1.  The result carries the
  class dtype (uint8..int64), so isnumeric/isinteger
  below read it correctly.  single rounds to float32.
- cast(x,type) is the same conversion named by text,
  also to 'double', 'logical' and 'char';
  cast(x,'like',p) takes the class of p.
- intmin([type]) is the smallest value of the class
  (int32 when unnamed), typed.
- isnumeric: numeric classes only (logical/char/string/
  cell/struct are false).  isinteger: integer classes.
  isfloat: single/double.
- swapbytes reverses the byte order within each element
  of a numeric array, keeping the class.
- typecast(x,type) reinterprets the little-endian byte
  stream (column-major for vectors, column by column
  for matrices) in the new class; the byte count must
  be a multiple of the new element size.

Witness: fuzz_222.py, seeded differential fuzz against
the documented MathWorks contract implemented
independently in the harness (Python integers, NumPy
dtypes, struct byte packing): 1,780 cases on each of
seeds 222222 / 2718 / 42, mismatches BEFORE this module
462 / 471 / 458 -- 1,391 / 5,340.  After this module:
144 / 153 / 148 -- 445 / 5,340, every remaining mismatch
a defect in mr.py below (all_any_all 128, all_any_vecdim
119, all_any_empty 53, class_isa 118, intmin_max 27);
the coordinator patched all four classes in mr.py the
same run and the fuzz re-ran to 0 / 5,340 (step 222).  Exact before and after (0 mismatches on every
seed): bitand/bitor/bitxor with assumedtype and implicit
expansion (0/780), bitshift (0/600), bitcmp all forms
(0/480), bitget/bitset (0/660), and/or/xor/not/logical/
true/false and & | ~ incl. NaN/Inf/empty shapes,
all/any default dim, explicit dim and 3-D, and the
error contract (0/360).  Excluded as unverified:
bit-function output class under assumedtype (values
only judged), uint64/int64 magnitudes past 2^53,
complex input to integer conversion, bitcmp n wider
than the assumedtype, sparse/table/datetime inputs,
option case variants.

Defect classes in existing code (counts summed over the
three seeds after this module, minimal repro, expected,
actual, exact patch) -- all in mr.py, which an ext
module cannot override (the loader raises on a name
collision), recorded for the coordinator:

1. all/any 'all' and vecdim forms (all_any_all
   128/128, all_any_vecdim 119/119).  all([1 1;1 0],'all')
   wants scalar false, all(A,[1 2]) likewise; actual
   EvalError ("not a scalar" / "expected scalar"),
   because _any_all_builtin (mr.py 16663) reads a[1]
   only through scalar().  Patch: accept the text 'all'
   (reduce over every element) and a numeric vector of
   positive integer dims (reduce over those axes,
   keepdims, then _trim_nd), validating each dim.

2. all/any empty-shape reduction (all_any_empty
   53/118; the 0x0 and scalar cases are exact).
   all(zeros(0,3)) wants [true true true] and
   any(zeros(3,0)) wants a 1x0 logical; actual is a
   scalar in both, because _any_all_builtin returns
   _logical_scalar whenever arr.size == 0 before
   choosing the reduction axis.  Patch: choose the
   first non-singleton axis first (0 counts as
   non-singleton) and reduce along it; only the 0x0
   empty (and scalar) collapses to the scalar answer.

3. intmax ignores its class argument, bare intmin is
   not a call (intmin_max 27/49).  intmax('uint8')
   wants 255 (uint8); actual EvalError "intmax takes
   no input", and bare intmax returns an untyped double
   2147483647 instead of int32.  Bare intmin wants
   int32 -2147483648; actual EvalError "undefined
   variable", because the bare-builtin list at mr.py
   11061 names eps but not intmin (intmin() and
   intmin('uint8') work through this module).  Patch
   in mr.py: intmax accepts an optional integer-class
   name and returns the typed extreme (int32 when
   unnamed); add "intmin" beside "eps" in the bare
   zero-input builtin list.

4. class/isa do not know typed values (class_isa
   118/240; double/logical cases exact).
   class(uint8(1)) wants 'uint8', isa(single(1),
   'single') true, isa(uint8(1),'numeric') true;
   actual 'double', false, true only by the double
   fallback, because _class_name (mr.py 17397) maps
   every non-logical ndarray to "double".  Patch:
   _class_name reads the ndarray dtype (uint8..int64,
   float32 -> 'single', float64 -> 'double', complex
   likewise) and _isa_builtin gains the 'float' /
   'integer' targets MATLAB documents alongside
   'numeric'.  Until then arithmetic on typed values
   also widens to double in the core operators, so
   integer saturation in arithmetic (uint8(255)+1)
   is core work, not claimed here.

Guard: test_fuzz222.py (green pins for the exact
bitwise/logical contract and the names registered
here; TestCoreDefects222 one test per class above,
red until the coordinator patches mr.py).
"""

_INT_TYPES = {
    "uint8": (0, 255), "uint16": (0, 65535),
    "uint32": (0, 4294967295),
    "uint64": (0, 18446744073709551615),
    "int8": (-128, 127), "int16": (-32768, 32767),
    "int32": (-2147483648, 2147483647),
    "int64": (-9223372036854775808, 9223372036854775807),
}
_FLOAT_TYPES = {"single": "float32", "double": "float64"}
_CLASS_OF_DTYPE = {
    "uint8": "uint8", "uint16": "uint16",
    "uint32": "uint32", "uint64": "uint64",
    "int8": "int8", "int16": "int16", "int32": "int32",
    "int64": "int64", "float32": "single",
    "float64": "double", "complex64": "single",
    "complex128": "double", "bool": "logical",
}


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]

    def err(fname, msg):
        raise EvalError(f"{fname}: {msg}")

    def numeric_values(fname, v):
        """(float/complex ndarray, is_complex) for numeric,
        logical and char input; EvalError otherwise."""
        if isinstance(v, str):
            return np.array([[float(ord(c)) for c in v]],
                            dtype=float), False
        if type(v) is np.ndarray:
            if v.dtype == bool:
                return v.astype(float), False
            if np.iscomplexobj(v):
                return v, True
            if v.dtype.kind in "fiu":
                return v.astype(float), False
        err(fname, "ورودی باید عددی، منطقی یا نویسه باشد")

    def convert(fname, v, tname):
        if tname == "char":
            arr, _ = numeric_values(fname, v)
            flat = [chr(int(min(65535, max(0, round(x)))))
                    if np.isfinite(x) else "\x00"
                    for x in arr.ravel(order="F")]
            # char matrices are rows of text in Taraz only
            # as a single row; multi-row codes join by row
            rows = ["".join(flat[j * arr.shape[0] + i]
                            for j in range(arr.shape[1]))
                    for i in range(arr.shape[0])]
            return rows[0] if len(rows) == 1 else rows[0]
        if tname == "logical":
            arr, _ = numeric_values(fname, v)
            if np.any(np.isnan(arr.real if np.iscomplexobj(arr)
                                 else arr)):
                err(fname, "NaN به منطقی بدل نمی‌شود")
            return arr != 0
        arr, is_cx = numeric_values(fname, v)
        if tname in _FLOAT_TYPES:
            dt = np.dtype(_FLOAT_TYPES[tname])
            if is_cx:
                cdt = np.dtype("complex64" if tname == "single"
                               else "complex128")
                return arr.astype(cdt)
            return arr.astype(dt)
        if tname in _INT_TYPES:
            lo, hi = _INT_TYPES[tname]
            real = arr.real if is_cx else arr
            # elementwise through Python ints: float64
            # cannot hold the uint64/int64 extremes, so a
            # float clip-then-cast wraps them to 0/min
            out = np.empty(real.shape, dtype=np.dtype(tname))
            for idx in np.ndindex(real.shape) \
                    if real.size else []:
                v = float(real[idx])
                if np.isnan(v):
                    out[idx] = 0
                elif np.isinf(v):
                    out[idx] = hi if v > 0 else lo
                else:
                    r = np.sign(v) * np.floor(abs(v) + 0.5)
                    out[idx] = min(hi, max(lo, int(r)))
            return out
        err(fname, f"کلاس «{tname}» شناخته‌شده نیست")

    def class_of(v):
        if type(v) is np.ndarray:
            return _CLASS_OF_DTYPE.get(v.dtype.name)
        if isinstance(v, str):
            return "char"
        return None

    def make_convert(tname):
        def run(it, a):
            if len(a) != 1:
                err(tname, f"یک ورودی می‌گیرد: {tname}(x)")
            return convert(tname, a[0], tname)
        return run

    def cast(it, a):
        if len(a) == 2:
            tname = text_of(a[1])
            if tname is None:
                err("cast", "نام کلاس باید متن باشد: "
                            "cast(x, 'uint8')")
            tname = tname.strip().lower()
        elif len(a) == 3 and (text_of(a[1]) or "").strip() \
                .lower() == "like":
            tname = class_of(a[2])
            if tname is None:
                err("cast", "نمونهٔ 'like' کلاس عددی ندارد")
        else:
            err("cast", "cast(x, type) یا cast(x, 'like', p)")
        if tname not in _INT_TYPES and tname not in \
                _FLOAT_TYPES and tname not in ("logical",
                                               "char"):
            err("cast", f"کلاس «{tname}» شناخته‌شده نیست")
        return convert("cast", a[0], tname)

    def intmin(it, a):
        if len(a) > 1:
            err("intmin", "intmin یا intmin('uint8')")
        tname = "int32"
        if a:
            tname = (text_of(a[0]) or "").strip().lower()
            if tname not in _INT_TYPES:
                err("intmin", "نام کلاس صحیح می‌خواهد: "
                              "intmin('uint8')")
        return np.array([[_INT_TYPES[tname][0]]],
                        dtype=np.dtype(tname))

    def swapbytes(it, a):
        if len(a) != 1:
            err("swapbytes", "یک ورودی می‌گیرد: swapbytes(x)")
        v = a[0]
        if type(v) is not np.ndarray or v.dtype == bool \
                or v.dtype.kind not in "fiu":
            err("swapbytes", "آرایهٔ عددی می‌خواهد")
        return v.byteswap().copy()

    def typecast(it, a):
        if len(a) != 2:
            err("typecast", "typecast(x, type)")
        tname = (text_of(a[1]) or "").strip().lower()
        if tname in _INT_TYPES:
            dt = np.dtype(tname)
        elif tname in _FLOAT_TYPES:
            dt = np.dtype(_FLOAT_TYPES[tname])
        else:
            err("typecast", f"کلاس «{tname}» شناخته‌شده نیست")
        v = a[0]
        if type(v) is not np.ndarray or v.dtype.kind \
                not in "fiub":
            err("typecast", "آرایهٔ عددی یا منطقی می‌خواهد")
        src = v.astype(np.uint8) if v.dtype == bool else v
        if src.ndim > 2 or (src.shape[0] > 1
                            and src.shape[1] > 1):
            # matrix: each column's byte stream separately
            cols = []
            for j in range(src.shape[1]):
                raw = src[:, j].astype(
                    src.dtype.newbyteorder("<")).tobytes()
                if len(raw) % dt.itemsize:
                    err("typecast", "شمار بایت‌ها مضرب اندازهٔ "
                                    "کلاس تازه نیست")
                cols.append(np.frombuffer(raw, dtype=dt))
            return np.column_stack(cols) if cols else \
                np.empty((0, 0), dtype=dt)
        flat = src.ravel(order="F")
        raw = flat.astype(src.dtype.newbyteorder("<")) \
            .tobytes()
        if len(raw) % dt.itemsize:
            err("typecast", "شمار بایت‌ها مضرب اندازهٔ کلاس "
                            "تازه نیست")
        out = np.frombuffer(raw, dtype=dt)
        if src.shape[0] > 1:      # column stays column
            return out.reshape(-1, 1).copy()
        return out.reshape(1, -1).copy()

    cat = "عدد و ماتریس"
    entries = {}
    for tname in list(_INT_TYPES) + ["single"]:
        entries[tname] = (
            make_convert(tname),
            f"y = {tname}(x)\nبدل‌کردن به کلاس {tname}: گردکردن "
            f"به نزدیک‌ترین (نیمه دور از صفر)، اشباع در بازهٔ "
            f"کلاس، NaN به صفر.\nمثال: y = {tname}(2.5)",
            (1, 1), cat)
    entries["cast"] = (
        cast,
        "y = cast(x, type)  یا  y = cast(x, 'like', p)\n"
        "بدل‌کردن x به کلاس نام‌برده یا کلاس نمونهٔ p.\n"
        "مثال: y = cast(300, 'uint8')",
        (-3, 1), cat)
    entries["intmin"] = (
        intmin,
        "y = intmin  یا  y = intmin('uint8')\n"
        "کوچک‌ترین مقدار کلاس صحیح (بی‌نام: int32).\n"
        "مثال: y = intmin('int8')",
        (-1, 1), cat)
    entries["swapbytes"] = (
        swapbytes,
        "y = swapbytes(x)\nترتیب بایت‌های هر عنصر آرایهٔ "
        "عددی را وارونه می‌کند و کلاس را نگه می‌دارد.\n"
        "مثال: y = swapbytes(uint16(1))",
        (1, 1), cat)
    entries["typecast"] = (
        typecast,
        "y = typecast(x, type)\nبایت‌های x را بی‌تغییر در "
        "کلاس تازه بازخوانی می‌کند (little-endian).\n"
        "مثال: y = typecast(uint8([1 0]), 'uint16')",
        (2, 1), cat)
    return entries
