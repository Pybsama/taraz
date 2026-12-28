"""Plan-2 step 377 (Lane 1): file-I/O defects D1-D11 of
fuzz374-fa.md (1351/18111 elements mismatched before this module).

Each defect checked against the documented MathWorks contract:

- D1 fread size Inf (and [m Inf]) reads to end of file; the raw
  OverflowError is gone.  [A,count] is supported.
- D2 fread/fwrite precisions: the full documented table
  (int8..int64, uint8..uint64, single, the C/Fortran aliases,
  bitn/ubitn), the '*source' and 'source=>output' and
  'N*source' forms, skip, and a machinefmt argument; fopen's
  machinefmt/encoding arguments are recorded and honoured.
  Conversion to an integer precision saturates, as MATLAB's
  numeric conversion does.  Plain 'char' keeps the core's
  text result (test_mr pins it); 'char=>double' gives codes.
- D3 fopen(fid) query: filename (full path for r/r+ opens),
  permission, machinefmt, encoding; an invalid fid gives empty
  char vectors for every output.  The fuzz reference expected
  permission 'r' for a file opened 'r'; the fopen page states
  the permission includes 'b' when the file was opened in
  binary mode and lists 'r' among the binary-mode forms, so
  the documented 'rb' is returned and that sub-claim is
  rejected (6 fuzz elements stay mismatched on it).
- D4 writematrix/writecell/writetable 'WriteMode','append'
  (text and spreadsheet), plus 'overwrite'/'inplace'/
  'overwritesheet'/'replacefile', WriteVariableNames,
  QuoteStrings, Encoding and FileType for the writers.
- D5 readtable auto-detects a header row: a numeric first row
  is data with Var1.. names, a text first row is the header;
  an explicit ReadVariableNames still wins.  NumHeaderLines
  is supported for text files.
- D6 readmatrix 'Range' indexes file rows, header included,
  for text and spreadsheet files; the 'A1:B2' form works too.
- D7 load of an ASCII numeric file returns the matrix (and
  assigns it to a variable named after the file with no
  output); '-ascii' forces the reading.  save '-ascii'
  (with '-double'/'-tabs') writes plain text, 8 significant
  digits by default and 16 with '-double'.
- D8 delete of a missing file warns (MATLAB:DELETE:
  FileNotFound) and execution continues; several files may be
  named in one call.
- D9 exist 'class' returns 8 for a known or user-defined
  class; exist(folder,'file') returns 7.
- D10 fileparts ignores a trailing separator:
  fileparts('/a/b/') is folder '/a', name 'b', ext ''.
- D11 mkdir of an existing folder returns status 1 with the
  message 'Directory already exists.' (and warns when the
  message output is not requested); mkdir(parent,name) and
  the third msgID output work.

No new builtin names.  Invalid input raises EvalError, never a
raw Python error.
"""
import codecs
import csv
import glob as _glob
import io
import math
import os
import re
import struct as _struct
import sys
import tempfile


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    as_array = H["as_array"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def scalar_num(v):
        if type(v) is np.ndarray and v.size == 1 \
                and v.dtype != bool \
                and not np.iscomplexobj(v):
            return float(v.ravel()[0])
        return None

    def truthy(v):
        if isinstance(v, bool):
            return v
        if type(v) is np.ndarray and v.size == 1:
            return bool(v.ravel()[0])
        x = scalar_num(v)
        if x is None:
            return None
        return x != 0

    def file_info(it):
        return it.__dict__.setdefault("_compat377_files", {})

    # ------------------------------------------------------ fopen
    MACHINEFMTS = {
        "n": "ieee-le", "native": "ieee-le",
        "b": "ieee-be", "ieee-be": "ieee-be",
        "l": "ieee-le", "ieee-le": "ieee-le",
        "s": "ieee-be.l64", "ieee-be.l64": "ieee-be.l64",
        "a": "ieee-le.l64", "ieee-le.l64": "ieee-le.l64",
    }

    def parse_permission(name, perm):
        """(base, binary) with base like 'r', 'w+', 'A'; the
        documented forms are r/w/a/A/W with optional '+' and
        an optional 'b' (binary, the default) or 't' (text)."""
        if not perm or perm[0] not in "rwaAW":
            err(name, f"اجازهٔ نامعتبر {perm!r}؛ r یا w یا a "
                      "با + و b یا t اختیاری")
        rest = perm[1:]
        base = perm[0]
        if rest.startswith("+"):
            base += "+"
            rest = rest[1:]
        if rest.endswith("+") and "+" not in base:
            base += "+"
            rest = rest[:-1]
        if rest in ("", "b"):
            return base, True
        if rest == "t":
            return base, False
        err(name, f"اجازهٔ نامعتبر {perm!r}؛ r یا w یا a "
                  "با + و b یا t اختیاری")

    def fopen(it, a):
        # query form: fopen(fid)
        if len(a) == 1 and scalar_num(a[0]) is not None:
            fid = int(scalar_num(a[0]))
            if fid in (0, 1, 2):
                perm = "rb" if fid == 0 else "ab"
                return multi_out(it, ["", perm, "ieee-le",
                                      "UTF-8"])
            handle = it._files.get(fid)
            if handle is None:
                return multi_out(it, ["", "", "", ""])
            info = file_info(it).get(fid)
            if info is None:
                mode = getattr(handle, "mode", "rb")
                base = mode.rstrip("bt") or "r"
                info = (getattr(handle, "name", ""), base, True,
                        "ieee-le", "UTF-8")
            filename, base, binary, machinefmt, encoding = info
            if base[0] == "r":
                filename = os.path.abspath(filename)
            perm = base + ("b" if binary else "t")
            return multi_out(it, [filename, perm, machinefmt,
                                  encoding])
        if not a or text_of(a[0]) is None:
            err("fopen", "fopen('data.txt', 'r') یا fopen(fid) "
                         "برای پرس‌وجو")
        filename = text_of(a[0])
        if filename == "all" and len(a) == 1:
            return ORIG["fopen"](it, a)
        perm_in = text_of(a[1]) if len(a) > 1 else "r"
        if perm_in is None:
            err("fopen", "اجازه رشته است: 'r' یا 'w' یا 'a'")
        base, binary = parse_permission("fopen", perm_in)
        machinefmt = "ieee-le"
        if len(a) > 2:
            mf = text_of(a[2])
            if mf is None or mf.lower() not in MACHINEFMTS:
                err("fopen", "machinefmt یکی از 'n' و 'b' و "
                             "'l' و 's' و 'a' است")
            machinefmt = MACHINEFMTS[mf.lower()]
        encoding = "UTF-8"
        if len(a) > 3:
            enc = text_of(a[3])
            if enc is None:
                err("fopen", "encoding رشته است، مثل 'UTF-8'")
            encoding = enc
        if len(a) > 4:
            err("fopen", "حداکثر چهار ورودی می‌خواهد")
        path = os.path.expanduser(filename) \
            if filename.startswith("~") else filename
        if base[0] == "r" and not os.path.exists(path):
            # MATLAB searches the path for a read open
            for folder in it._search_dirs():
                cand = os.path.join(folder, path)
                if os.path.isfile(cand):
                    path = cand
                    break
        core_perm = {"A": "a", "W": "w"}.get(base[0], base[0]) \
            + ("+" if "+" in base else "")
        saved = it._nout_stack[-1]
        it._nout_stack[-1] = 2
        try:
            result = ORIG["fopen"](it, [path, core_perm])
        finally:
            it._nout_stack[-1] = saved
        fid_arr, msg = result[0], result[1]
        fid = int(np.asarray(fid_arr).ravel()[0])
        if fid >= 3:
            file_info(it)[fid] = (path, base, binary,
                                  machinefmt, encoding)
            return multi_out(it, [fid_arr, msg, machinefmt,
                                  encoding])
        return multi_out(it, [fid_arr, msg, "", ""])

    def open_handle(it, a, name):
        if not a or scalar_num(a[0]) is None:
            err(name, "شناسهٔ فایل می‌خواهد")
        fid = int(scalar_num(a[0]))
        handle = it._files.get(fid)
        if handle is None:
            err(name, f"شناسهٔ فایل {fid} باز نیست")
        return fid, handle

    def endian_of(it, fid, machinefmt):
        if machinefmt is not None:
            return ">" if "be" in machinefmt else "<"
        info = file_info(it).get(fid)
        if info is not None and "be" in info[3]:
            return ">"
        return "<" if sys.byteorder == "little" else ">"

    def long64_of(it, fid, machinefmt):
        if machinefmt is not None:
            return machinefmt.endswith(".l64")
        info = file_info(it).get(fid)
        return bool(info) and info[3].endswith(".l64")

    def encoding_of(it, fid):
        info = file_info(it).get(fid)
        enc = info[4] if info else "UTF-8"
        try:
            return codecs.lookup(enc).name
        except (LookupError, ValueError):
            return "utf-8"

    # ------------------------------------------- fread / fwrite
    # precision name -> (struct code, canonical class)
    PRECISIONS = {
        "uint8": ("B", "uint8"), "uchar": ("B", "uint8"),
        "unsigned char": ("B", "uint8"),
        "uint16": ("H", "uint16"), "ushort": ("H", "uint16"),
        "uint32": ("I", "uint32"), "uint": ("I", "uint32"),
        "ulong": ("I", "uint32"), "uint64": ("Q", "uint64"),
        "int8": ("b", "int8"), "schar": ("b", "int8"),
        "signed char": ("b", "int8"),
        "integer*1": ("b", "int8"),
        "int16": ("h", "int16"), "short": ("h", "int16"),
        "integer*2": ("h", "int16"),
        "int32": ("i", "int32"), "int": ("i", "int32"),
        "integer*4": ("i", "int32"), "long": ("i", "int32"),
        "int64": ("q", "int64"), "integer*8": ("q", "int64"),
        "single": ("f", "single"), "float": ("f", "single"),
        "float32": ("f", "single"), "real*4": ("f", "single"),
        "double": ("d", "double"),
        "float64": ("d", "double"), "real*8": ("d", "double"),
        "char": ("c", "char"), "char*1": ("c", "char"),
    }
    OUT_DTYPES = {
        "double": np.float64, "single": np.float32,
        "int8": np.int8, "int16": np.int16,
        "int32": np.int32, "int64": np.int64,
        "uint8": np.uint8, "uint16": np.uint16,
        "uint32": np.uint32, "uint64": np.uint64,
        "logical": bool,
    }
    INT_RANGES = {
        "int8": (-128, 127), "int16": (-32768, 32767),
        "int32": (-2147483648, 2147483647),
        "int64": (-9223372036854775808, 9223372036854775807),
        "uint8": (0, 255), "uint16": (0, 65535),
        "uint32": (0, 4294967295),
        "uint64": (0, 18446744073709551615),
    }

    def bit_source(src):
        m = re.fullmatch(r"(u?)bit(\d+)", src)
        if not m:
            return None
        n = int(m.group(2))
        if not 1 <= n <= 64:
            return None
        return (m.group(1) == "u", n)

    def smallest_class(unsigned, nbits):
        for bits in (8, 16, 32, 64):
            if nbits <= bits:
                return ("uint" if unsigned else "int") + str(bits)
        return "uint64" if unsigned else "int64"

    def parse_precision(name, text, for_write=False):
        """(repeat, source, output class or None for fwrite)."""
        s = text.strip().lower()
        repeat, star = 1, False
        m = re.match(r"^(\d+)\*(.+)$", s)
        if m:
            repeat, s = int(m.group(1)), m.group(2)
            if repeat < 1:
                err(name, f"دقت {text!r} نامعتبر است")
        elif s.startswith("*"):
            star, s = True, s[1:]
        if "=>" in s:
            if star or for_write:
                err(name, f"دقت {text!r} نامعتبر است")
            src, out = (part.strip() for part in s.split("=>", 1))
        else:
            src, out = s, None
        bits = bit_source(src)
        if src not in PRECISIONS and bits is None:
            err(name, f"دقت {text!r} پشتیبانی نمی‌شود؛ نمونه: "
                      "'uint8' و 'int16' و 'single' و 'double' "
                      "و '*char' و 'ubit12'")
        if for_write:
            return repeat, src, None
        if star:
            out = smallest_class(*bits) if bits \
                else PRECISIONS[src][1]
        elif out is not None:
            if out in PRECISIONS:
                out = PRECISIONS[out][1]
            elif out not in OUT_DTYPES:
                err(name, f"کلاس خروجی {out!r} در دقت "
                          f"{text!r} نامعتبر است")
        elif src in ("char", "char*1"):
            out = "char"  # core convention, pinned by test_mr
        else:
            out = "double"
        return repeat, src, out

    def convert_values(vals, out):
        """numpy values -> the output class, saturating like
        MATLAB's numeric conversion (NaN becomes 0)."""
        if out == "double":
            return np.asarray(vals, dtype=np.float64)
        if out == "single":
            return np.asarray(vals, dtype=np.float32)
        if out == "logical":
            return np.asarray(vals) != 0
        lo, hi = INT_RANGES[out]
        arr = np.asarray(vals)
        if arr.dtype.kind == "f":
            arr = np.where(np.isnan(arr), 0.0, np.rint(arr))
            arr = np.clip(arr, lo, hi)
        elif arr.dtype.kind in "iu":
            arr = np.clip(arr.astype(object), lo, hi)
            return np.array(arr, dtype=OUT_DTYPES[out])
        return arr.astype(OUT_DTYPES[out])

    def shape_result(vals, out, size, count):
        """vals: 1-D converted array of `count` read values."""
        if size is not None and len(size) == 2:
            m, n = size
            if math.isinf(n):
                cols = int(math.ceil(count / m)) if m else 0
                total = m * cols
            else:
                cols, total = int(n), m * int(n)
            if total > count:
                pad = np.zeros(total - count, dtype=vals.dtype)
                vals = np.concatenate([vals, pad])
            return vals[:total].reshape((m, cols), order="F")
        if count == 0:
            return np.empty((0, 0), dtype=vals.dtype)
        return vals.reshape(-1, 1)

    def read_bits(handle, target, repeat, skip, unsigned, nbits,
                  big_endian):
        start = handle.tell()
        data = handle.read()
        total_bits = len(data) * 8

        def bit_at(pos):
            byte = data[pos // 8]
            if big_endian:
                return (byte >> (7 - pos % 8)) & 1
            return (byte >> (pos % 8)) & 1

        vals, pos, in_block = [], 0, 0
        while len(vals) < target and pos < total_bits:
            take = min(nbits, total_bits - pos)
            value = 0
            if big_endian:
                for k in range(take):
                    value = (value << 1) | bit_at(pos + k)
                if take < nbits:
                    value <<= (nbits - take)
            else:
                for k in range(take):
                    value |= bit_at(pos + k) << k
            pos += take
            if not unsigned and take == nbits \
                    and value >= (1 << (nbits - 1)):
                value -= (1 << nbits)
            vals.append(value)
            in_block += 1
            if in_block == repeat:
                in_block = 0
                if skip:
                    pos += skip
                    if len(vals) >= target:
                        break
        consumed = min(pos, total_bits) \
            if vals else 0
        handle.seek(start + int(math.ceil(consumed / 8))
                    if consumed else start)
        return vals

    def fread(it, a):
        fid, handle = open_handle(it, a, "fread")
        size, precision, skip, machinefmt = None, "uint8", 0, None
        seen_precision = False
        for v in a[1:]:
            t = text_of(v)
            if t is not None:
                if seen_precision \
                        and t.strip().lower() in MACHINEFMTS:
                    machinefmt = MACHINEFMTS[t.strip().lower()]
                elif not seen_precision:
                    precision, seen_precision = t, True
                else:
                    err("fread", f"ورودی رشته‌ای ناشناخته {t!r}")
            else:
                arr = as_array(v)
                if isinstance(arr, str) \
                        or not isinstance(arr, np.ndarray):
                    err("fread", "اندازه یا skip عدد است")
                flat = [float(x) for x in arr.ravel()]
                if size is None and not seen_precision:
                    size = flat
                elif len(flat) == 1:
                    if flat[0] != int(flat[0]):
                        err("fread", "skip عدد صحیح است")
                    skip = int(flat[0])
                else:
                    err("fread", "skip اسکالر است")
        repeat, src, out = parse_precision("fread", precision)
        # size validation
        if size is None:
            target, shape = math.inf, None
        elif len(size) == 1:
            n = size[0]
            if math.isinf(n) and n > 0:
                target, shape = math.inf, None
            elif n < 0 or n != int(n):
                err("fread", "اندازه عدد صحیح نامنفی یا Inf است")
            else:
                target, shape = int(n), [int(n)]
        elif len(size) == 2:
            m, n = size
            if math.isinf(m) or m < 0 or m != int(m) \
                    or (not math.isinf(n)
                        and (n < 0 or n != int(n))):
                err("fread", "اندازه [m n] با m متناهی و "
                             "نامنفی است؛ n می‌تواند Inf باشد")
            shape = [int(m), n]
            target = math.inf if math.isinf(n) \
                else int(m) * int(n)
        else:
            err("fread", "اندازه اسکالر یا [m n] است")
        if skip < 0 and math.isinf(target):
            err("fread", "skip منفی با اندازهٔ Inf نمی‌آید")
        endian = endian_of(it, fid, machinefmt)
        bits = bit_source(src)
        try:
            if bits is not None:
                unsigned, nbits = bits
                vals = read_bits(handle, target, repeat, skip,
                                 unsigned, nbits,
                                 endian == ">")
                count = len(vals)
                converted = convert_values(
                    np.array(vals, dtype=np.int64)
                    if not unsigned or nbits < 64
                    else np.array(vals, dtype=np.uint64), out) \
                    if out != "char" else None
                if out == "char":
                    return multi_out(it, [
                        "".join(chr(min(max(int(v), 0), 0xFFFF))
                                for v in vals),
                        _mr._scalar_array(float(count))])
                return multi_out(it, [
                    shape_result(converted, out, shape, count),
                    _mr._scalar_array(float(count))])
            code, _canonical = PRECISIONS[src]
            if src in ("long", "ulong") \
                    and long64_of(it, fid, machinefmt):
                code = "q" if src == "long" else "Q"
            if code == "c":
                enc = encoding_of(it, fid)
                if math.isinf(target) and skip == 0:
                    text = handle.read().decode(enc,
                                                errors="replace")
                    return multi_out(it, [
                        text if out == "char" else
                        shape_result(convert_values(
                            np.array([ord(c) for c in text],
                                     dtype=np.int64), out),
                            out, shape, len(text)),
                        _mr._scalar_array(float(len(text)))])
                decoder = codecs.getincrementaldecoder(enc)(
                    errors="replace")
                chars, in_block = [], 0
                while len(chars) < target:
                    byte = handle.read(1)
                    if not byte:
                        break
                    piece = decoder.decode(byte)
                    if not piece:
                        continue
                    chars.extend(piece)
                    in_block += len(piece)
                    if in_block >= repeat:
                        in_block = 0
                        if skip:
                            handle.seek(skip, 1)
                text = "".join(chars)[:int(target)] \
                    if not math.isinf(target) else "".join(chars)
                count = len(text)
                if out == "char":
                    return multi_out(it, [
                        text, _mr._scalar_array(float(count))])
                converted = convert_values(
                    np.array([ord(c) for c in text],
                             dtype=np.int64), out)
                return multi_out(it, [
                    shape_result(converted, out, shape, count),
                    _mr._scalar_array(float(count))])
            itemsize = _struct.calcsize(code)
            dtype = np.dtype(endian + {
                "b": "i1", "B": "u1", "h": "i2", "H": "u2",
                "i": "i4", "I": "u4", "q": "i8", "Q": "u8",
                "f": "f4", "d": "f8"}[code])
            if skip == 0:
                raw = handle.read() if math.isinf(target) \
                    else handle.read(int(target) * itemsize)
                count = len(raw) // itemsize
                vals = np.frombuffer(raw[:count * itemsize],
                                     dtype=dtype)
            else:
                got, in_block = [], 0
                while len(got) < target:
                    raw = handle.read(itemsize)
                    if len(raw) < itemsize:
                        break
                    got.append(_struct.unpack(endian + code,
                                              raw)[0])
                    in_block += 1
                    if in_block == repeat:
                        in_block = 0
                        handle.seek(skip, 1)
                count = len(got)
                vals = np.array(got, dtype=np.float64) \
                    if code in "fd" else \
                    np.array(got, dtype=np.int64) \
                    if code in "bhiq" else \
                    np.array(got, dtype=np.uint64)
            if out == "char":
                text = "".join(
                    chr(min(max(int(v), 0), 0xFFFF))
                    for v in np.asarray(vals).ravel())
                return multi_out(it, [
                    text, _mr._scalar_array(float(count))])
            converted = convert_values(
                np.asarray(vals).astype(
                    np.float64 if code in "fd" else vals.dtype),
                out)
            return multi_out(it, [
                shape_result(converted, out, shape, count),
                _mr._scalar_array(float(count))])
        except (OSError, ValueError) as e:
            if isinstance(e, EvalError):
                raise
            err("fread", f"خواندن از شناسهٔ {fid} نشد ({e})")

    def fwrite(it, a):
        if not a or scalar_num(a[0]) is None:
            err("fwrite", "fwrite(fid, A)")
        fid = int(scalar_num(a[0]))
        if len(a) < 2:
            err("fwrite", "fwrite(fid, A)")
        precision, skip, machinefmt = "uint8", 0, None
        seen_precision = False
        for v in a[2:]:
            t = text_of(v)
            if t is not None:
                if seen_precision \
                        and t.strip().lower() in MACHINEFMTS:
                    machinefmt = MACHINEFMTS[t.strip().lower()]
                elif not seen_precision:
                    precision, seen_precision = t, True
                else:
                    err("fwrite", f"ورودی رشته‌ای ناشناخته {t!r}")
            elif scalar_num(v) is not None:
                if scalar_num(v) != int(scalar_num(v)):
                    err("fwrite", "skip عدد صحیح است")
                skip = int(scalar_num(v))
            else:
                err("fwrite", "skip اسکالر است")
        repeat, src, _out = parse_precision("fwrite", precision,
                                            for_write=True)
        endian = endian_of(it, fid, machinefmt)
        # values, column-major
        value = a[1]
        text_value = text_of(value)
        if text_value is not None:
            codes = [ord(c) for c in text_value]
            vals = np.array(codes, dtype=np.int64)
        elif type(value) is np.ndarray:
            if np.iscomplexobj(value):
                err("fwrite", "عدد مختلط نوشته نمی‌شود؛ بخش "
                              "حقیقی یا موهومی را جدا بده")
            vals = value.ravel(order="F")
            if vals.dtype == bool:
                vals = vals.astype(np.int64)
        else:
            arr = as_array(value)
            if isinstance(arr, str) \
                    or not isinstance(arr, np.ndarray):
                err("fwrite", "A عددی یا رشته‌ای است")
            if np.iscomplexobj(arr):
                err("fwrite", "عدد مختلط نوشته نمی‌شود")
            vals = arr.ravel(order="F")
        count = int(vals.size)
        handle = it._files.get(fid)
        if handle is None and fid not in (1, 2):
            err("fwrite", f"شناسهٔ فایل {fid} باز نیست")
        bits = bit_source(src)
        try:
            if bits is not None:
                unsigned, nbits = bits
                lo = 0 if unsigned else -(1 << (nbits - 1))
                hi = (1 << nbits) - 1 if unsigned \
                    else (1 << (nbits - 1)) - 1
                stream = []  # (bit) in file order
                in_block = 0
                for v in vals:
                    x = float(v)
                    if math.isnan(x) or x < lo or x > hi:
                        word = (1 << nbits) - 1
                    else:
                        word = int(round(x)) & ((1 << nbits) - 1)
                    order = range(nbits - 1, -1, -1) \
                        if endian == ">" else range(nbits)
                    stream.extend((word >> k) & 1 for k in order)
                    in_block += 1
                    if in_block == repeat:
                        in_block = 0
                        if skip > 0:
                            stream.extend([0] * skip)
                raw = bytearray()
                for i in range(0, len(stream), 8):
                    chunk = stream[i:i + 8]
                    byte = 0
                    for j, bit in enumerate(chunk):
                        if endian == ">":
                            byte |= bit << (7 - j)
                        else:
                            byte |= bit << j
                    raw.append(byte)
                payload = bytes(raw)
            else:
                code, _canonical = PRECISIONS[src]
                if src in ("long", "ulong") \
                        and long64_of(it, fid, machinefmt):
                    code = "q" if src == "long" else "Q"
                if code == "c":
                    if text_value is not None:
                        payload = text_value.encode(
                            encoding_of(it, fid),
                            errors="replace")
                    else:
                        text = "".join(
                            chr(min(max(int(round(float(v))), 0),
                                    0xFFFF)) for v in vals)
                        payload = text.encode(
                            encoding_of(it, fid),
                            errors="replace")
                    if skip:
                        err("fwrite", "skip با دقت 'char' "
                                      "پشتیبانی نمی‌شود")
                elif code in "fd":
                    dtype = np.dtype(endian
                                     + ("f4" if code == "f"
                                        else "f8"))
                    packed = np.asarray(vals, dtype=np.float64) \
                        .astype(dtype)
                    payload = packed.tobytes()
                else:
                    canonical = PRECISIONS[src][1]
                    if src in ("long", "ulong") \
                            and long64_of(it, fid, machinefmt):
                        canonical = "int64" if src == "long" \
                            else "uint64"
                    converted = convert_values(vals, canonical)
                    dtype = np.dtype(endian + {
                        "b": "i1", "B": "u1", "h": "i2",
                        "H": "u2", "i": "i4", "I": "u4",
                        "q": "i8", "Q": "u8"}[code])
                    payload = converted.astype(dtype).tobytes()
            if handle is None:
                it.output.append(
                    payload.decode("utf-8", errors="replace"))
                return _mr._scalar_array(float(count))
            if skip == 0 or bits is not None:
                handle.write(payload)
            else:
                itemsize = len(payload) // count if count else 0
                in_block = 0
                for i in range(count):
                    handle.write(payload[i * itemsize:
                                         (i + 1) * itemsize])
                    in_block += 1
                    if in_block == repeat:
                        in_block = 0
                        handle.seek(skip, 1)
            handle.flush()
        except (OSError, ValueError) as e:
            if isinstance(e, EvalError):
                raise
            err("fwrite", f"نوشتن در شناسهٔ {fid} نشد ({e})")
        return _mr._scalar_array(float(count))

    # ------------------------------------- writematrix & friends
    def split_writer_options(name, args):
        """Extract the options the core does not know; the rest
        go to the core validator unchanged."""
        special, rest = {}, []
        if len(args) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        for i in range(0, len(args), 2):
            key = text_of(args[i])
            if key is None:
                err(name, "نام گزینه باید رشته باشد")
            low = key.lower()
            if low in ("writemode", "quotestrings", "encoding",
                       "filetype", "writevariablenames"):
                special[low] = args[i + 1]
            else:
                rest.extend([args[i], args[i + 1]])
        return special, rest

    def format_cell(v):
        if v is None or (isinstance(v, float)
                         and math.isnan(v)):
            return ""
        if v is True:
            return "true"
        if v is False:
            return "false"
        if isinstance(v, float):
            return repr(v)
        return v

    def write_text_rows(name, path, rows, delim, append,
                        quote_strings, encoding):
        need_newline = False
        if append and os.path.isfile(path) \
                and os.path.getsize(path) > 0:
            with open(path, "rb") as f:
                f.seek(-1, 2)
                need_newline = f.read(1) not in (b"\n", b"\r")
        quoting = csv.QUOTE_MINIMAL
        if quote_strings is True:
            quoting = csv.QUOTE_NONNUMERIC
        elif quote_strings is False:
            quoting = csv.QUOTE_NONE
        try:
            with open(path, "a" if append else "w",
                      encoding=encoding, newline="") as f:
                if need_newline:
                    f.write("\n")
                writer = csv.writer(
                    f, delimiter=delim, quoting=quoting,
                    escapechar="\\" if quoting == csv.QUOTE_NONE
                    else None)
                for row in rows:
                    writer.writerow([format_cell(v) for v in row])
        except (OSError, UnicodeError) as e:
            err(name, f"فایل نوشته نشد: {path} ({e})")

    def make_writer(name):
        def run(it, a):
            if len(a) < 2 or text_of(a[1]) is None:
                return ORIG[name](it, a)
            path = text_of(a[1])
            special, rest = split_writer_options(name, a[2:])
            if not special:
                return ORIG[name](it, [a[0], path] + rest)
            allowed = {"delimiter": "str", "sheet": "str"}
            if name == "writetable":
                allowed["writerownames"] = "any"
            opts = _mr._file_options(name, rest, allowed)
            mode = text_of(special.get("writemode"))
            if "writemode" in special and mode is None:
                err(name, "WriteMode رشته است: 'append' یا "
                          "'overwrite'")
            mode = mode.lower() if mode else None
            if mode not in (None, "append", "overwrite",
                            "inplace", "overwritesheet",
                            "replacefile"):
                err(name, f"WriteMode ناشناخته {mode!r}؛ "
                          "'append' یا 'overwrite' یا "
                          "'inplace' یا 'overwritesheet' یا "
                          "'replacefile'")
            quote = special.get("quotestrings")
            quote = truthy(quote) if quote is not None else None
            if "quotestrings" in special and quote is None:
                err(name, "QuoteStrings منطقی است")
            encoding = text_of(special.get("encoding")) \
                or "utf-8"
            try:
                encoding = codecs.lookup(encoding).name
            except (LookupError, ValueError):
                err(name, f"Encoding ناشناخته "
                          f"{special.get('encoding')!r}")
            filetype = text_of(special.get("filetype"))
            if filetype is not None:
                filetype = filetype.lower()
                if filetype not in ("text", "spreadsheet"):
                    err(name, "FileType 'text' یا "
                              "'spreadsheet' است")
            write_names = special.get("writevariablenames")
            write_names = truthy(write_names) \
                if write_names is not None else None
            if "writevariablenames" in special \
                    and write_names is None:
                err(name, "WriteVariableNames منطقی است")
            ext = os.path.splitext(path)[1].lower()
            spreadsheet = filetype == "spreadsheet" or (
                filetype is None and ext in (".xlsx", ".xlsm"))
            if not spreadsheet and filetype is None \
                    and ext not in (".csv", ".txt", ".dat", ""):
                err(name, f"پسوند {ext!r} پشتیبانی نمی‌شود؛ "
                          ".csv یا .txt یا .xlsx")
            append = mode == "append"
            existing = os.path.isfile(path) \
                and os.path.getsize(path) > 0
            # rows
            if name == "writematrix":
                rows = _mr._matrix_rows(a[0], name)
            elif name == "writecell":
                rows = _mr._cell_rows(a[0], name)
            else:
                if not isinstance(a[0], TableArray):
                    err(name, "writetable(T, 'file.csv')")
                t = a[0]
                write_rows = bool(opts.get("writerownames")) \
                    and t.rownames is not None
                header = (["Row"] if write_rows else []) \
                    + list(t.names)
                data = []
                for i in range(t.height):
                    row = ([t.rownames[i]] if write_rows
                           else []) + [
                        _mr._table_cell_text(c, i)
                        for c in t.cols]
                    data.append(row)
                if write_names is False:
                    rows = data
                elif append and existing \
                        and write_names is not True:
                    rows = data  # no repeated heading row
                else:
                    rows = [header] + data
            if spreadsheet:
                sheet = opts.get("sheet", "Sheet1")
                if append and existing:
                    old = _mr._xlsx_read(path, sheet=sheet)
                    _mr._xlsx_write(path, old + rows,
                                    sheet=sheet)
                elif mode in ("inplace", "overwritesheet",
                              "replacefile", "overwrite", None) \
                        and write_names is not False \
                        and name != "writetable":
                    return ORIG[name](it, [a[0], path] + rest)
                else:
                    _mr._xlsx_write(path, rows, sheet=sheet)
                return None
            delim = opts.get("delimiter", ",")
            delim = _mr._DELIMITER_NAMES.get(delim.lower(),
                                             delim)
            if not isinstance(delim, str) or len(delim) != 1:
                err(name, "Delimiter یک نویسه یا نام آن است")
            write_text_rows(name, path, rows, delim, append,
                            quote, encoding)
            return None
        return run

    # ------------------------------------------------- readtable
    def data_like(cell):
        """A cell that reads as data, not as a heading."""
        if cell is None:
            return False
        if isinstance(cell, bool):
            return True
        if isinstance(cell, (int, float)):
            return True
        text = str(cell).strip()
        if text == "":
            return False
        if text.lower() in ("true", "false", "nan", "inf",
                            "-inf", "+inf", "na", "<missing>"):
            return True
        try:
            float(text.replace(",", ""))
            return True
        except ValueError:
            pass
        try:
            _mr._parse_datetime_text(text)
            return any(c.isdigit() for c in text) \
                and ("-" in text or "/" in text)
        except Exception:
            return False

    def header_decision(rows):
        if not rows:
            return False
        first = rows[0]
        text_cols = [j for j, cell in enumerate(first)
                     if str(cell).strip() != ""
                     and not data_like(cell)]
        if not text_cols:
            return False
        nonempty = [c for c in first if str(c).strip() != ""]
        if all(not data_like(c) for c in nonempty):
            return True
        if len(rows) < 2:
            return False
        return any(j < len(rows[1]) and data_like(rows[1][j])
                   for j in text_cols)

    def readtable(it, a):
        if not a or text_of(a[0]) is None:
            return ORIG["readtable"](it, a)
        path = text_of(a[0])
        opts_args = list(a[1:])
        # an import-options struct or an explicit
        # ReadVariableNames delegates unchanged
        if opts_args and text_of(opts_args[0]) is None:
            return ORIG["readtable"](it, a)
        if len(opts_args) % 2:
            return ORIG["readtable"](it, a)
        pairs = {}
        for i in range(0, len(opts_args), 2):
            key = text_of(opts_args[i])
            if key is None:
                return ORIG["readtable"](it, a)
            pairs[key.lower()] = opts_args[i + 1]
        if "readvariablenames" in pairs:
            return ORIG["readtable"](it, [path] + opts_args)
        num_header = pairs.pop("numheaderlines", None)
        if num_header is not None:
            num_header = scalar_num(num_header)
            if num_header is None or num_header < 0 \
                    or num_header != int(num_header):
                err("readtable", "NumHeaderLines عدد صحیح "
                                 "نامنفی است")
            num_header = int(num_header)
            opts_args = [v for i in range(0, len(opts_args), 2)
                         if text_of(opts_args[i]).lower()
                         != "numheaderlines"
                         for v in (opts_args[i],
                                   opts_args[i + 1])]
        ext = os.path.splitext(path)[1].lower()
        if ext == ".json":
            return ORIG["readtable"](it, [path] + opts_args)
        if ext in (".xlsx", ".xlsm"):
            if num_header:
                err("readtable", "NumHeaderLines برای فایل "
                                 "متنی پشتیبانی می‌شود")
            sheet = pairs.get("sheet")
            rows = _mr._xlsx_read(
                path, sheet=text_of(sheet)
                if sheet is not None else None)
            rows = [[("" if v is None else v) for v in row]
                    for row in rows]
            decision = header_decision(rows)
            return ORIG["readtable"](
                it, [path] + opts_args
                + ["ReadVariableNames",
                   np.array([[1.0 if decision else 0.0]])])
        try:
            with open(path, encoding="utf-8-sig") as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            err("readtable", f"فایل پیدا نشد: {path}")
        except OSError as e:
            err("readtable", f"فایل خوانده نشد: {path} "
                             f"({e.strerror})")
        if num_header:
            lines = lines[num_header:]
        nonempty = [ln for ln in lines if ln.strip() != ""]
        delim = text_of(pairs.get("delimiter"))
        if delim is not None:
            delim = _mr._DELIMITER_NAMES.get(delim.lower(),
                                             delim)
        elif nonempty:
            delim = _mr._detect_delimiter(nonempty)
        else:
            delim = ","
        if delim == " ":
            rows = [ln.split() for ln in nonempty[:2]]
        elif delim and len(delim) == 1:
            rows = [r for r in csv.reader(
                io.StringIO("\n".join(nonempty[:2])),
                delimiter=delim, skipinitialspace=True) if r]
        else:
            rows = []
        decision = header_decision(rows)
        extra = ["ReadVariableNames",
                 np.array([[1.0 if decision else 0.0]])]
        if not num_header:
            return ORIG["readtable"](it, [path] + opts_args
                                     + extra)
        suffix = ext if ext in (".csv", ".txt", ".dat") \
            else ".csv"
        fd, tmp = tempfile.mkstemp(prefix="taraz377_",
                                   suffix=suffix)
        try:
            with os.fdopen(fd, "w", encoding="utf-8",
                           newline="") as f:
                f.write("\n".join(lines))
                if lines:
                    f.write("\n")
            return ORIG["readtable"](it, [tmp] + opts_args
                                     + extra)
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass

    # ------------------------------------------------ readmatrix
    def parse_range(name, value):
        text = text_of(value)
        if text is not None:
            m = re.fullmatch(
                r"\$?([A-Za-z]+)\$?(\d+)"
                r"(?::\$?([A-Za-z]+)\$?(\d+))?", text.strip())
            if not m:
                err(name, f"Range {text!r} نامعتبر است؛ "
                          "'A1:B2' یا [r1 c1 r2 c2]")
            c1 = _mr._col_index(m.group(1))
            r1 = int(m.group(2))
            c2 = _mr._col_index(m.group(3)) if m.group(3) \
                else c1
            r2 = int(m.group(4)) if m.group(4) else r1
            return [r1, c1 + 1, r2, c2 + 1]
        arr = as_array(value)
        if isinstance(arr, str) \
                or not isinstance(arr, np.ndarray):
            err(name, "Range بردار [r1 c1 r2 c2] یا 'A1:B2' است")
        vals = [float(v) for v in arr.ravel()]
        if len(vals) != 4 or any(v != int(v) for v in vals):
            err(name, "Range باید [r1 c1 r2 c2] با اندیس "
                      "۱-مبنا و r2>=r1 و c2>=c1 باشد")
        return [int(v) for v in vals]

    def readmatrix(it, a):
        if not a or text_of(a[0]) is None:
            return ORIG["readmatrix"](it, a)
        path = text_of(a[0])
        if len(a) % 2 == 0:
            return ORIG["readmatrix"](it, a)
        pairs, order = {}, []
        for i in range(1, len(a), 2):
            key = text_of(a[i])
            if key is None:
                return ORIG["readmatrix"](it, a)
            pairs[key.lower()] = a[i + 1]
            order.append(key.lower())
        known = {"delimiter", "numheaderlines",
                 "decimalseparator", "sheet", "range"}
        if "range" not in pairs or not set(order) <= known:
            return ORIG["readmatrix"](it, a)
        r1, c1, r2, c2 = parse_range("readmatrix",
                                     pairs["range"])
        if r1 < 1 or c1 < 1 or r2 < r1 or c2 < c1:
            err("readmatrix", "Range باید [r1 c1 r2 c2] با "
                              "اندیس ۱-مبنا و r2>=r1 و "
                              "c2>=c1 باشد")
        ext = os.path.splitext(path)[1].lower()
        if ext == ".json":
            return ORIG["readmatrix"](it, a)
        if ext in (".xlsx", ".xlsm"):
            sheet = pairs.get("sheet")
            rows = _mr._xlsx_read(
                path, sheet=text_of(sheet)
                if sheet is not None else
                (scalar_num(sheet) if sheet is not None
                 else None))
            if r1 > len(rows):
                err("readmatrix", "آغاز Range بیرون از دادهٔ "
                                  "فایل است")
            sliced = rows[r1 - 1:r2]
            # a heading row inside the range is skipped, as
            # readmatrix does for the whole file
            while sliced and any(isinstance(v, str)
                                 for v in sliced[0]) \
                    and not any(isinstance(v, (int, float))
                                and not isinstance(v, bool)
                                for v in sliced[0]):
                sliced = sliced[1:]
            matrix = _mr._rows_to_matrix(sliced)
            if matrix.shape[1] and c1 > matrix.shape[1]:
                err("readmatrix", "آغاز Range بیرون از دادهٔ "
                                  "فایل است")
            return matrix[:, c1 - 1:c2]
        try:
            with open(path, encoding="utf-8-sig",
                      newline="") as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            err("readmatrix", f"فایل پیدا نشد: {path}")
        except OSError as e:
            err("readmatrix", f"فایل خوانده نشد: {path} "
                              f"({e.strerror})")
        lines = [ln for ln in lines if ln.strip() != ""]
        if r1 > len(lines):
            err("readmatrix", "آغاز Range بیرون از دادهٔ "
                              "فایل است")
        sliced = lines[r1 - 1:r2]
        rest = []
        for key in order:
            if key == "range" or key == "sheet":
                continue
            if key == "numheaderlines" and r1 > 1:
                continue  # range already counts file rows
            rest.extend([key, pairs[key]])
        suffix = ext if ext in (".csv", ".txt", ".dat") \
            else ".csv"
        fd, tmp = tempfile.mkstemp(prefix="taraz377_",
                                   suffix=suffix)
        try:
            with os.fdopen(fd, "w", encoding="utf-8",
                           newline="") as f:
                f.write("\n".join(sliced))
                if sliced:
                    f.write("\n")
            matrix = ORIG["readmatrix"](it, [tmp] + rest)
        finally:
            try:
                os.remove(tmp)
            except OSError:
                pass
        if matrix.shape[1] and c1 > matrix.shape[1]:
            err("readmatrix", "آغاز Range بیرون از دادهٔ "
                              "فایل است")
        return matrix[:, c1 - 1:c2]

    # ------------------------------------------------- load/save
    def parse_ascii_matrix(name, path):
        try:
            with open(path, encoding="utf-8-sig") as f:
                text = f.read()
        except FileNotFoundError:
            err(name, f"فایل پیدا نشد: {path}")
        except (OSError, UnicodeDecodeError) as e:
            err(name, f"فایل خوانده نشد: {path} ({e})")
        rows = []
        for line in text.splitlines():
            line = line.split("%", 1)[0].strip()
            if not line:
                continue
            tokens = [t for t in re.split(r"[\s,;]+", line)
                      if t]
            row = []
            for tok in tokens:
                try:
                    row.append(float(tok))
                except ValueError:
                    err(name, f"متن ناشناخته در فایل ASCII: "
                              f"{tok!r}؛ فایل باید جدول "
                              "مستطیلی عددی باشد")
            rows.append(row)
        if not rows:
            return np.empty((0, 0))
        width = len(rows[0])
        if any(len(r) != width for r in rows):
            err(name, "فایل ASCII باید جدول مستطیلی با شمار "
                      "برابر در هر سطر باشد")
        return np.array(rows, dtype=float)

    def load(it, a):
        if not a:
            return ORIG["load"](it, a)
        filename = text_of(a[0])
        if filename is None:
            return ORIG["load"](it, a)
        flags, names = set(), []
        for v in a[1:]:
            t = text_of(v)
            if t is None:
                return ORIG["load"](it, a)
            if t.startswith("-"):
                flags.add(t.lower())
            else:
                names.append(t)
        if flags - {"-ascii", "-mat"}:
            return ORIG["load"](it, a)
        ext = os.path.splitext(filename)[1].lower()
        if "-mat" in flags or (ext == ".mat"
                               and "-ascii" not in flags):
            return ORIG["load"](it, [filename]
                                + [v for v in a[1:]
                                   if text_of(v) is None
                                   or not text_of(v)
                                   .startswith("-")])
        path = filename
        if not ext:
            if os.path.isfile(filename + ".mat") \
                    and "-ascii" not in flags:
                return ORIG["load"](it, a)
            if not os.path.isfile(path):
                return ORIG["load"](it, a)
        if names:
            err("load", "نام متغیر فقط برای فایل .mat است؛ "
                        "فایل ASCII یک ماتریس می‌دهد")
        if os.path.isfile(path):
            with open(path, encoding="utf-8",
                      errors="replace") as f:
                head = f.readline().strip()
            if head == _mr._MAT_MAGIC:
                return ORIG["load"](it, [path])
        matrix = parse_ascii_matrix("load", path)
        if it._nout_stack[-1] >= 1:
            return matrix
        base = os.path.splitext(os.path.basename(path))[0]
        var = re.sub(r"[^A-Za-z0-9_]", "_", base)
        if not var or not (var[0].isalpha() or var[0] == "_"):
            var = "x" + var
        it.env[var[:63]] = matrix
        return None

    def save(it, a):
        args = list(a)
        filename = "matlab.mat"
        if args and text_of(args[0]) is not None \
                and not text_of(args[0]).startswith("-"):
            filename = text_of(args.pop(0))
        flags, names = set(), []
        for v in args:
            t = text_of(v)
            if t is None:
                return ORIG["save"](it, a)
            if t.startswith("-"):
                flags.add(t.lower())
            else:
                names.append(t)
        if not flags & {"-ascii", "-double", "-tabs", "-tab"}:
            return ORIG["save"](it, a)
        if flags - {"-ascii", "-double", "-tabs", "-tab"}:
            err("save", "گزینهٔ ناشناخته؛ با '-ascii' فقط "
                        "'-double' و '-tabs' می‌آید")
        workspace = _mr._workspace_vars(it)
        if names:
            missing = [n for n in names if n not in workspace]
            if missing:
                err("save", "متغیر تعریف‌نشده: "
                            + ", ".join(missing))
            chosen = [(n, workspace[n]) for n in names]
        else:
            chosen = sorted(workspace.items())
        fmt = "%.15e" if "-double" in flags else "%.7e"
        delim = "\t" if flags & {"-tabs", "-tab"} else "   "
        lines = []
        for var_name, value in chosen:
            if isinstance(value, str):
                arr = np.array([[float(ord(c)) for c in value]])
            elif type(value) is np.ndarray:
                arr = value
                if arr.ndim > 2:
                    arr = np.squeeze(arr)
                if arr.ndim > 2:
                    err("save", f"متغیر {var_name} چندبعدی "
                                "است و در ASCII نمی‌نشیند")
                if arr.ndim == 1:
                    arr = arr.reshape(1, -1)
                if arr.dtype == bool:
                    arr = arr.astype(float)
            else:
                err("save", f"متغیر {var_name} عددی نیست و در "
                            "فایل ASCII نمی‌نشیند")
            for row in arr:
                cells = []
                for v in row:
                    if np.iscomplexobj(arr):
                        cells.append(fmt % float(np.real(v)))
                        cells.append(fmt % float(np.imag(v)))
                    else:
                        cells.append(fmt % float(v))
                lines.append(delim.join(cells))
        try:
            with open(filename, "w", encoding="utf-8",
                      newline="") as f:
                for line in lines:
                    f.write(line + "\n")
        except OSError as e:
            err("save", f"نوشتن {filename} نشد ({e})")
        return None

    # ------------------------------------- delete/exist/fileparts
    def delete(it, a):
        if not a or any(text_of(v) is None for v in a):
            return ORIG["delete"](it, a)
        for v in a:
            name = text_of(v)
            paths = _glob.glob(name) \
                if any(c in name for c in "*?[") else [name]
            if not paths:
                _mr._warn(it, f"File '{name}' not found.",
                          "MATLAB:DELETE:FileNotFound")
                continue
            for path in paths:
                if os.path.isdir(path):
                    err("delete", f"{path} پوشه است؛ rmdir بزن")
                if not os.path.exists(path):
                    _mr._warn(it, f"File '{path}' not found.",
                              "MATLAB:DELETE:FileNotFound")
                    continue
                try:
                    os.remove(path)
                except OSError as e:
                    err("delete", f"{path} پاک نشد "
                                  f"({e.strerror})")
        return None

    KNOWN_CLASSES = {
        "double", "single", "logical", "char", "string",
        "cell", "struct", "table", "timetable", "categorical",
        "datetime", "duration", "calendarDuration",
        "function_handle", "int8", "int16", "int32", "int64",
        "uint8", "uint16", "uint32", "uint64",
        "containers.Map", "dictionary", "tall", "gpuArray",
        "onCleanup", "chebfun", "griddedInterpolant",
        "scatteredInterpolant",
    }

    def is_class(it, name):
        if name in KNOWN_CLASSES or name in it.classes:
            return True
        return any(cls.rsplit(".", 1)[-1] == name
                   for cls in it.classes)

    def exist(it, a):
        if not a or text_of(a[0]) is None:
            err("exist", "exist('name') یا exist('f','file')")
        name = text_of(a[0])
        kind = text_of(a[1]).lower() if len(a) > 1 else None
        if len(a) > 2 or (len(a) > 1 and kind is None):
            err("exist", "exist(name) یا exist(name, type)")
        is_var = name in it.env \
            and name not in _mr._CONSTANTS
        is_file = os.path.isfile(name) \
            or it._find_file(name) is not None
        is_dir = os.path.isdir(name) \
            or it._package_path(name.split(".")) is not None
        is_builtin = name in _mr.BUILTINS
        if kind is not None:
            if kind == "var":
                code = 1 if is_var else 0
            elif kind == "file":
                code = 2 if is_file else 7 if is_dir else 0
            elif kind == "dir":
                code = 7 if is_dir else 0
            elif kind == "builtin":
                code = 5 if is_builtin else 0
            elif kind == "class":
                code = 8 if is_class(it, name) else 0
            else:
                err("exist", "نوع 'var' یا 'file' یا 'dir' یا "
                             "'builtin' یا 'class' است")
            return _mr._scalar_array(float(code))
        if is_var:
            code = 1
        elif is_file or name in it.functions:
            code = 2
        elif is_builtin:
            code = 5
        elif is_dir:
            code = 7
        elif is_class(it, name):
            code = 8
        else:
            code = 0
        return _mr._scalar_array(float(code))

    def fileparts(it, a):
        if len(a) != 1 or text_of(a[0]) is None:
            err("fileparts", "[folder, name, ext] = "
                             "fileparts(path)")
        path = text_of(a[0])
        sep = os.sep
        stripped = path.rstrip(sep)
        if stripped == "":
            folder, base = (sep if path.startswith(sep)
                            else ""), ""
            return multi_out(it, [folder, base, ""])
        folder, base = os.path.split(stripped)
        name, ext = os.path.splitext(base)
        return multi_out(it, [folder, name, ext])

    def mkdir(it, a):
        if len(a) == 1 and text_of(a[0]) is not None:
            path = text_of(a[0])
        elif len(a) == 2 and text_of(a[0]) is not None \
                and text_of(a[1]) is not None:
            path = os.path.join(text_of(a[0]), text_of(a[1]))
        else:
            err("mkdir", "mkdir('folder') یا "
                         "mkdir(parent, 'folder')")
        if os.path.isdir(path):
            msg = "Directory already exists."
            if it._nout_stack[-1] <= 1:
                _mr._warn(it, msg,
                          "MATLAB:MKDIR:DirectoryExists")
            return multi_out(it, [_mr._scalar_array(1.0), msg,
                                  "MATLAB:MKDIR:DirectoryExists"])
        try:
            os.makedirs(path)
        except OSError as e:
            msg = e.strerror or str(e)
            if it._nout_stack[-1] == 0:
                err("mkdir", f"{path} ساخته نشد ({msg})")
            return multi_out(it, [_mr._scalar_array(0.0), msg,
                                  ""])
        return multi_out(it, [_mr._scalar_array(1.0), "", ""])

    def entry(name, fn, note, arity=None):
        help_text = HELP.get(name)
        help_text = help_text + "\n" + note \
            if help_text else note
        return (fn, help_text,
                arity or ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "فایل و مسیر"))

    return {
        "fopen": entry(
            "fopen", fopen,
            "[filename, permission, machinefmt, encoding] = "
            "fopen(fid) شناسهٔ باز را پرس‌وجو می‌کند؛ اجازهٔ "
            "حالت باینری 'b' دارد، مثل 'rb'. شناسهٔ نامعتبر "
            "چهار رشتهٔ تهی می‌دهد. fopen(file, perm, "
            "machinefmt, encoding) نیز پشتیبانی می‌شود.",
            arity=(-1, 4)),
        "fread": entry(
            "fread", fread,
            "[A, count] = fread(fid, size, precision, skip, "
            "machinefmt)؛ اندازه Inf یا [m Inf] تا پایان "
            "فایل می‌خواند و دقت‌های int16 و uint32 و single "
            "و '*int16' و 'int16=>single' و 'ubit12' و "
            "مانند آن‌ها پشتیبانی می‌شوند.",
            arity=(-1, 2)),
        "fwrite": entry(
            "fwrite", fwrite,
            "count = fwrite(fid, A, precision, skip, "
            "machinefmt)؛ دقت‌های عددی مستند و bitn/ubitn "
            "با اشباع هنگام تبدیل نوشته می‌شوند."),
        "writematrix": entry(
            "writematrix", make_writer("writematrix"),
            "گزینهٔ 'WriteMode','append' به فایل موجود "
            "می‌افزاید؛ 'overwrite' پیش‌فرض است."),
        "writecell": entry(
            "writecell", make_writer("writecell"),
            "گزینهٔ 'WriteMode','append' به فایل موجود "
            "می‌افزاید؛ 'overwrite' پیش‌فرض است."),
        "writetable": entry(
            "writetable", make_writer("writetable"),
            "گزینهٔ 'WriteMode','append' به فایل موجود "
            "می‌افزاید و سطر سربرگ را تکرار نمی‌کند؛ "
            "'WriteVariableNames',false سربرگ را حذف "
            "می‌کند."),
        "readtable": entry(
            "readtable", readtable,
            "سطر نخست عددی داده است و نام‌ها Var1 و Var2 "
            "می‌شوند؛ سطر نخست متنی سربرگ است. گزینهٔ "
            "'NumHeaderLines' برای فایل متنی پشتیبانی "
            "می‌شود."),
        "readmatrix": entry(
            "readmatrix", readmatrix,
            "گزینهٔ 'Range' سطرهای خود فایل را می‌شمارد، "
            "سربرگ هم در شمار است؛ صورت 'A1:B2' نیز "
            "پذیرفته است."),
        "load": entry(
            "load", load,
            "فایل ASCII عددی ماتریس می‌دهد: A = "
            "load('data.txt')؛ بی‌خروجی متغیری هم‌نام فایل "
            "ساخته می‌شود و '-ascii' خواندن متنی را "
            "تحمیل می‌کند."),
        "save": entry(
            "save", save,
            "save(file, 'a', '-ascii') متن ساده با هشت رقم "
            "معنادار می‌نویسد؛ '-double' شانزده رقم و "
            "'-tabs' جداکنندهٔ تب می‌دهد."),
        "delete": entry(
            "delete", delete,
            "delete فایل نبوده هشدار می‌دهد و اجرا ادامه "
            "می‌یابد؛ چند فایل در یک فراخوانی پذیرفته است."),
        "exist": entry(
            "exist", exist,
            "exist(name,'class') برای کلاس شناخته‌شده 8 و "
            "exist(folder,'file') برابر 7 است."),
        "fileparts": entry(
            "fileparts", fileparts,
            "اسلش پایانی نادیده گرفته می‌شود: "
            "fileparts('/a/b/') پوشهٔ '/a' و نام 'b' "
            "می‌دهد."),
        "mkdir": entry(
            "mkdir", mkdir,
            "[status, msg, msgID] = mkdir(folder)؛ پوشهٔ "
            "موجود status=1 و پیام 'Directory already "
            "exists.' می‌دهد و mkdir(parent, name) نیز "
            "کار می‌کند.",
            arity=(-1, 3)),
    }
