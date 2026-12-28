"""Plan-2 step 225 (Lane 1): isletter / isspace /
isstrprop -- all three were undefined in Taraz (probed
2026-12-24; the step-221 is* predicates cover type and
matrix properties, but per-character classification was
the genuine gap).

Documented semantics followed (MathWorks pages read
2026-12-24):
- isletter(A) / isspace(A): A a character array or
  string scalar gives a logical array over its
  characters (letters / Unicode whitespace); any other
  input gives logical 0; a nonscalar string array is
  an error (isstrprop is the documented route there).
- isstrprop(str,category[,'ForceCellOutput',tf]):
  category is one of alpha, alphanum, cntrl, digit,
  graphic, lower, print, punct, wspace, upper, xdigit,
  classified by the Unicode standard.  A character
  array, string scalar or numeric array (numbers are
  Unicode character codes, floating values rounded to
  the nearest integer) gives a logical array of the
  same size; a cell array of character vectors or a
  nonscalar string array gives a cell array of logical
  row vectors; ForceCellOutput true forces the cell
  form (1x1) for the scalar-text/numeric inputs too.
- graphic excludes unassigned, whitespace, line and
  paragraph separators, control, private-use and
  surrogate characters; print is graphic plus char(32)
  only; wspace is the Unicode White_Space set (the
  ANSI C whitespace plus NBSP and friends); digit is
  the Unicode decimal-digit category; punct is the
  Unicode punctuation categories; xdigit is 0-9a-fA-F.

Witness: test_compat225.py -- 9 of 11 guard tests red
before (all undefined-function errors; the two
error-assertion tests passed vacuously), green after;
reference values are the documented MathWorks examples
named in the test docstring.  Builtins +3.
"""
import unicodedata

_CATEGORIES = (
    "alpha", "alphanum", "cntrl", "digit", "graphic",
    "lower", "print", "punct", "wspace", "upper",
    "xdigit",
)

# Unicode White_Space property (includes the ANSI C set
# ' ', \t, \n, \v, \f, \r).
_WSPACE = frozenset(
    chr(c) for c in (
        0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0,
        0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004,
        0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200A,
        0x2028, 0x2029, 0x202F, 0x205F, 0x3000,
    ))


def _classify(ch, category):
    cat = unicodedata.category(ch)
    if category == "alpha":
        return cat[0] == "L"
    if category == "digit":
        return cat == "Nd"
    if category == "alphanum":
        return cat[0] == "L" or cat == "Nd"
    if category == "cntrl":
        return cat == "Cc"
    if category == "lower":
        return cat == "Ll"
    if category == "upper":
        return cat == "Lu"
    if category == "punct":
        return cat[0] == "P"
    if category == "wspace":
        return ch in _WSPACE
    if category == "xdigit":
        return ch in "0123456789abcdefABCDEF"
    if category == "graphic":
        return cat not in ("Cn", "Co", "Cs", "Cc",
                           "Zl", "Zp") \
            and ch not in _WSPACE
    if category == "print":
        return ch == " " or _classify(ch, "graphic")
    raise AssertionError(category)


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    CAT = "منطقی و ماسک"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def row(s, category):
        return np.asarray(
            [[_classify(ch, category) for ch in s]],
            dtype=bool).reshape(1, len(s))

    def cell_grid(grid, category):
        return CellArray(
            [[row(s, category) for s in r] for r in grid],
            ncols=len(grid[0]) if grid else 0)

    # ---------- isletter / isspace ----------
    def _char_predicate(name, category):
        def run(it, args):
            if len(args) != 1:
                err(name, f"TF = {name}(A)")
            v = args[0]
            if isinstance(v, str):
                return row(v, category)
            if isinstance(v, StringArray):
                if v.size != 1:
                    err(name, "آرایهٔ رشته‌ای غیراسکالر "
                              "خطاست؛ برای آن isstrprop "
                              "را به کار ببرید")
                s = v.data[0][0]
                if s is None:
                    return H["logical_scalar"](False)
                return row(s, category)
            return H["logical_scalar"](False)
        return run

    # ---------- isstrprop ----------
    def _numeric_grid(name, v, category):
        a = np.asarray(v)
        if a.dtype == bool or np.iscomplexobj(a) \
                or not np.issubdtype(a.dtype, np.number):
            err(name, "ورودی رشته، نویسه، سلول نویسه‌ای "
                      "یا آرایهٔ عددی (کد نویسه) است")
        if a.ndim > 2:
            err(name, "آرایهٔ عددی حداکثر دوبعدی است")
        out = np.zeros(a.shape, dtype=bool)
        for idx in np.ndindex(a.shape):
            x = float(a[idx])
            if not np.isfinite(x):
                err(name, "کد نویسه باید متناهی باشد")
            code = int(np.floor(x + 0.5)) if x >= 0 \
                else -int(np.floor(-x + 0.5))
            if code < 0 or code > 0x10FFFF:
                err(name, "کد نویسه بیرون از بازهٔ "
                          "یونیکد است")
            out[idx] = _classify(chr(code), category)
        return out

    def isstrprop(it, args):
        if len(args) < 2:
            err("isstrprop",
                "TF = isstrprop(str, category)")
        category = text_of(args[1])
        if category is None \
                or category.strip().lower() \
                not in _CATEGORIES:
            err("isstrprop",
                "رده یکی از این‌هاست: "
                + "، ".join(_CATEGORIES))
        category = category.strip().lower()
        opts = H["name_value"](
            "isstrprop", list(args[2:]),
            ("ForceCellOutput",))
        force = False
        if "ForceCellOutput" in opts:
            fv = np.asarray(opts["ForceCellOutput"])
            if fv.size != 1 or fv.dtype != bool \
                    and not np.issubdtype(
                        fv.dtype, np.number):
                err("isstrprop",
                    "ForceCellOutput مقدار منطقی "
                    "اسکالر است (true یا false)")
            x = float(fv.ravel()[0])
            if x not in (0.0, 1.0):
                err("isstrprop",
                    "ForceCellOutput مقدار منطقی "
                    "اسکالر است (true یا false)")
            force = bool(x)

        v = args[0]
        if isinstance(v, str):
            result = row(v, category)
            return CellArray([[result]]) if force \
                else result
        if isinstance(v, StringArray):
            if v.size == 1 and not force:
                s = v.data[0][0]
                if s is None:
                    err("isstrprop",
                        "رشتهٔ گمشده (missing) رده‌بندی "
                        "نویسه ندارد")
                return row(s, category)
            grid = []
            for r in v.data:
                out = []
                for s in r:
                    if s is None:
                        err("isstrprop",
                            "رشتهٔ گمشده (missing) "
                            "رده‌بندی نویسه ندارد")
                    out.append(s)
                grid.append(out)
            return cell_grid(grid, category)
        if isinstance(v, CellArray):
            grid = []
            for r in v.data:
                out = []
                for c in r:
                    t = text_of(c)
                    if t is None:
                        err("isstrprop",
                            "سلول‌ها باید بردار "
                            "نویسه‌ای باشند")
                    out.append(t)
                grid.append(out)
            if not grid:
                return CellArray(
                    [], ncols=v.shape[1])
            return cell_grid(grid, category)
        if type(v) is np.ndarray:
            result = _numeric_grid(
                "isstrprop", v, category)
            return CellArray([[result]]) if force \
                else result
        err("isstrprop",
            "ورودی رشته، نویسه، سلول نویسه‌ای یا "
            "آرایهٔ عددی (کد نویسه) است")

    return {
        "isletter": (
            _char_predicate("isletter", "alpha"),
            "TF = isletter(A)\nبرای آرایهٔ نویسه‌ای یا "
            "رشتهٔ اسکالر، آرایهٔ منطقی هم‌اندازه با "
            "نویسه‌ها می‌دهد که در جای حرف‌ها درست "
            "است؛ ورودی دیگر logical 0 می‌دهد و آرایهٔ "
            "رشته‌ای غیراسکالر خطاست (برای آن "
            "isstrprop).\nمثال: TF = isletter('A1,B2,C3')",
            (1, 1), CAT),
        "isspace": (
            _char_predicate("isspace", "wspace"),
            "TF = isspace(A)\nبرای آرایهٔ نویسه‌ای یا "
            "رشتهٔ اسکالر، آرایهٔ منطقی هم‌اندازه با "
            "نویسه‌ها می‌دهد که در جای فضای خالی "
            "(همهٔ فضای خالی یونیکد) درست است؛ ورودی "
            "دیگر logical 0 می‌دهد و آرایهٔ رشته‌ای "
            "غیراسکالر خطاست (برای آن isstrprop).\n"
            "مثال: TF = isspace('123 Main St.')",
            (1, 1), CAT),
        "isstrprop": (
            isstrprop,
            "TF = isstrprop(str, category)  یا  "
            "isstrprop(str, category, "
            "'ForceCellOutput', tf)\nهر نویسه را در "
            "ردهٔ خواسته می‌سنجد: alpha، alphanum، "
            "cntrl، digit، graphic، lower، print، "
            "punct، wspace، upper، xdigit (رده‌بندی "
            "یونیکد). نویسه، رشتهٔ اسکالر و آرایهٔ "
            "عددی (کد نویسه، گرد شده به نزدیک‌ترین "
            "صحیح) آرایهٔ منطقی می‌دهند؛ سلول نویسه‌ای "
            "و آرایهٔ رشته‌ای غیراسکالر سلول بردارهای "
            "منطقی می‌دهند و ForceCellOutput درست، "
            "فرم سلولی را تحمیل می‌کند.\n"
            "مثال: TF = isstrprop('ABC123','alpha')",
            (-1, 1), CAT),
    }
