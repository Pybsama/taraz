"""Plan-2 step 286 (Lane 2): text/string family fuzz.

Witness: fuzz286_scratch.py, seeds 286286/2718/42, 24,549
elementwise cases against Python str/re semantics adapted to
the documented MathWorks contract.  3,371 mismatches before
this module; the missing documented names fixed here are
splitlines and newline (546 elements).  Everything else is
catalogued in fuzz286-fa.md (append name collision, strcat
cell/string trailing spaces, extract missing/multiple,
insert pattern occurrences, join matrix default dim,
num2str precision, str2double complex, compose char kind,
cellstr/char array shapes, strjust cell padding, strip
pattern array and invalid side, regexprep $&, sprintf
unsigned/code/%#o).  prepend is not a documented MathWorks
name we can confirm and was not invented.

splitlines(str) splits at newline characters (CR, LF, CRLF):
a string scalar gives a column string array, a character
vector gives a column cell array of character vectors, a
missing string stays missing.  newline returns the newline
character as a character vector.
"""
import re

_NEWLINE_RE = re.compile(r"\r\n|\r|\n")


def register(H):
    EvalError = H["EvalError"]
    StringArray = H["StringArray"]
    CellArray = H["CellArray"]
    cat = "متن و رشته"

    def err(msg):
        raise EvalError(msg)

    def lines_of(text):
        if text is None:
            return [None]
        return _NEWLINE_RE.split(text)

    def splitlines(it, a):
        if len(a) != 1:
            err("splitlines یک ورودی می‌خواهد: "
                "newStr = splitlines(str)")
        v = a[0]
        if isinstance(v, str):
            return CellArray([[ln] for ln in lines_of(v)])
        if type(v).__name__ == "StringArray":
            rows, cols = v.shape
            if rows * cols == 1:
                return StringArray([[ln] for ln in
                                     lines_of(v.data[0][0])])
            # Array input: split each element along dimension 1;
            # every element must yield the same number of lines.
            per = [[lines_of(v.data[r][c]) for c in range(cols)]
                   for r in range(rows)]
            counts = {len(x) for row in per for x in row}
            if len(counts) != 1:
                err("splitlines: شمار خط‌های عناصر آرایه یکسان "
                    "نیست؛ نتیجه سه‌بعدی در تراز نمی‌شود")
            k = counts.pop()
            return StringArray(
                [[per[r][c][i] for c in range(cols)]
                 for r in range(rows) for i in range(k)])
        if type(v).__name__ == "CellArray":
            flat = [c for row in v.data for c in row]
            if len(flat) == 1 and isinstance(flat[0], str):
                return CellArray([[ln] for ln in lines_of(flat[0])])
            err("splitlines: سلول تک‌عنصری نویسه‌ای پذیرفته است")
        err("splitlines: ورودی رشته یا بردار نویسه‌ای است")

    def newline(it, a):
        if len(a) != 0:
            err("newline ورودی نمی‌خواهد: chr = newline")
        return "\n"

    return {
        "splitlines": (
            splitlines,
            "newStr = splitlines(str)\n"
            "متن را در نویسه‌های خط تازه (CR و LF و CRLF) "
            "می‌شکند: رشتهٔ اسکالر آرایهٔ رشته‌ای ستونی و "
            "بردار نویسه‌ای سلول ستونی می‌دهد؛ رشتهٔ گمشده "
            "گمشده می‌ماند.\n"
            "مثال: newStr = splitlines(sprintf('a\\nb'))",
            (1, 1), cat),
        "newline": (
            newline,
            "chr = newline\n"
            "نویسهٔ خط تازه را به‌صورت بردار نویسه‌ای "
            "برمی‌گرداند.\n"
            "مثال: str = ['a' newline 'b']",
            (0, 1), cat),
    }
