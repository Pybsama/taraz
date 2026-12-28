"""Plan-2 step 218 (Lane 2): string family differential
fuzz.  Five documented names were absent from Taraz
entirely (every call died with "undefined function"):
compose, strjust, matches, extract, replaceBetween.
compose/matches/extract/replaceBetween landed in
ext_compat217.py (step 217, Lane 1), whose versions pass
the fuzz_218.py compose/extract/matches/replace_between
cases with 0 mismatches, so this module registers only
strjust -- the one absent name step 217 did not cover.
Semantics follow the MathWorks contract (pages read
2026-12-24):

- strjust(str[, side]): right (default), left or center
  justification by moving the whitespace already present;
  text without leading/trailing whitespace is unaltered;
  kind and shape are preserved, missing stays missing.

The rest of the family is core builtins in mr.py
(contains/startsWith/endsWith/count/erase/replace/split/
join/strip/strlength/strcmp/strcat family at 16591-16643
and 70679-70900, classic strfind/strrep/strtok/strsplit/
strjoin at 82976+) or ext_phase367_extract.py
(extractBefore/extractAfter/extractBetween/insertBefore/
insertAfter/pad/reverse); the loader raises on a name
collision, so those defects could not be fixed here and
were recorded below for the coordinator.

Witness: fuzz_218.py, seeded differential fuzz against
the documented MathWorks contract implemented
independently in the harness: 2,340 cases on each of
seeds 218218 / 2718 / 42, mismatches BEFORE this module
1072 / 1081 / 1076 -- 3,229 / 7,020 (the five absent
names alone 240/240 per seed).  After this module:
832 / 841 / 836 -- 2,509 / 7,020, every remaining
mismatch a defect in existing code below.  Exact today (0 mismatches on every seed):
contains/startsWith/endsWith incl. pattern arrays,
IgnoreCase, missing and empty pattern (0/720); replace
ordinary; split scalar and whitespace; strcmp/strcmpi/
strncmp/strncmpi/strcat char/strlength; strfind/strrep/
strtok/strsplit/strjoin ordinary; lower/upper/strtrim/
deblank incl. missing.  Excluded as unverified: unmatched
extractBefore/After/Between result, replace 'IgnoreCase',
strcat trailing-space trimming for string input, extract
with no match, strjust center with odd whitespace total,
row-vector split default orientation, pattern objects,
char matrices, option case/whitespace variants.

Defect classes in existing code (counts summed over the
three seeds after this module, minimal repro, expected,
actual, exact patch):

1. Kind not preserved by erase/replace/strip/split/join
   (kind_preserve 600/600).  erase('hello','l') wants char
   'heo', erase({'hello';'world'},'l') a cellstr, split
   ('a,b',',') a cell column, join({'a','b'},'-') a 1x1
   cell; actual is a StringArray in every case (the
   _text_pair/_split_builtin/_join_builtin paths always
   rebuild as StringArray).  Patch in mr.py: rebuild
   through the input kind (char -> char, CellArray ->
   CellArray, StringArray -> StringArray), as
   _cs41_rebuild already does for strrep/deblank.

2. split orientation, dim and match output (split_column
   135/135, split_dim 59/114, split_match 143/143).  split(["a,b";"c,d"],',')
   wants 2x2 [["a","b"],["c","d"]] (pieces along the
   first trailing singleton dimension); actual is its
   transpose.  split(str,delim,dim) ignores dim entirely
   (extra arguments are never read in _split_builtin), so
   dim=2 on a column vector and dim=1 likewise transpose
   wrongly, and split(...,0) succeeds instead of erroring.
   [x,m] = split("a,b,c",',') errors "split has 1 output"
   (arity ( -2,1) in BUILTIN_ARITY); m wants [";";";"]
   i.e. the delimiters in the same orientation, one
   fewer.  Patch in mr.py _split_builtin: orient by
   shape/dim, validate dim, return match via _multi_out,
   arity nout 2.

3. join dimension, delimiter array and missing shape
   (join_matrix 167/167, join_dim 115/146,
   join_dim_only 151/151, join_delim_array 136/136).  join(["a","b";"c","d"],'-') wants
   2x1 ["a-b";"c-d"] (last non-singleton dimension);
   actual joins down the columns giving 1x2, and any
   missing element collapses the whole result to a scalar
   missing instead of only its slice.  join(str,dim) and
   join(str,delim,dim) ignore/reject dim (join(["a";"b"],1)
   errors "delimiter must be text"; dim=0 succeeds), and
   a delimiter array (join(["a","b","c"],["-","_"]) wants
   "a-b_c") errors.  Patch in mr.py _join_builtin:
   default dim = last non-singleton, dim argument in
   either position, delimiter array with N-1 elements
   along the join dimension (broadcast on other dims),
   missing per slice, kind preserved (class 1).

4. count multi-pattern overlap (count 9/600).  count("abab",
   ["a","ab"]) wants 2 (patterns matched in order left to
   right, a segment matched once: "ab","ab"); actual 4,
   because _count_builtin sums hay.count(p) per pattern
   independently.  count("hello",["lo","lo"]) wants 1,
   actual 2.  Patch in mr.py _count_builtin: single
   left-to-right scan trying patterns in order.

5. erase IgnoreCase with the pattern's own case
   (erase 3/320).  erase("HELLO","l",'IgnoreCase',true) wants
   "HEO"; actual "HELLO", because _text_pair lowercases
   the needles and _erase_all then replaces them in the
   original-case text.  Patch in mr.py: erase scans the
   original text comparing case-insensitively (as the
   harness reference does), deleting the matched span.

6. extractBefore/After/Between and insertBefore/After:
   numeric positions, per-element patterns, Boundaries,
   missing (extract_pos 113/113, extract_between_pos
   116/116, extract_between_bounds 111/111,
   extract_pat_array 132/132, extract_missing 134/134,
   insert_pos 103/103, all in
   ext_phase367_extract.py).  extractBefore("hello",3)
   wants "he", extractAfter("hello",3) "lo",
   extractBetween("hello",2,4) "ell" (positions
   inclusive), extractBetween("aXbXc",'a','c',
   'Boundaries','inclusive') "aXbXc", extractBefore(
   ["hello";"world"],["l";"r"]) ["he";"wo"],
   insertBefore("hello",3,'Z') "heZllo", and a missing
   element propagates; actual is EvalError in every case
   (boundary() accepts only one nonempty text scalar and
   texts() rejects missing).  Patch in
   ext_phase367_extract.py: boundary may be a positive
   integer position (scalar or same size as str) or a
   same-size text array; extractBetween gains the
   'Boundaries' name-value; missing elements propagate.

7. pad forms and missing (pad_forms 119/119,
   ext_phase367).
   pad(["a";"bb"]) wants ["a ";"bb"] (pad to the longest),
   pad(str,'left') and pad(str,'0') likewise, pad("hi",6,
   '0') "hi0000", pad("hi",6,'left','0') "0000hi",
   pad(["a";missing],5) ["a    ";missing]; actual
   EvalError in every case (pad demands width first and
   rejects missing).  Patch in ext_phase367_extract.py
   pad(): parse the documented argument forms (width,
   side and pad character in any documented position),
   default width = longest element, missing propagates.

8. reverse missing (reverse_missing 104/104,
   ext_phase367).
   reverse(["ab";missing]) wants ["ba";missing]; actual
   EvalError "missing not accepted" from texts().  Patch:
   missing elements propagate in reverse (and, per
   class 6, in the extract/insert family).

9. Error contract (errors 48/180).  contains("abc","a",
   'IgnoreCase',"yes") succeeds (the value is coerced by
   bool()); split/join dim=0 succeed (class 2/3);
   strjoin(["a";"b"],'-') succeeds although strjoin input
   is documented 1-by-n.  Patch in mr.py: 'IgnoreCase'
   value must be a logical scalar; dim a positive
   integer; strjoin rejects a column input.

Coordinator integration (done, steps 217-220): the
mr.py patches (classes 1-5, 9) and the
ext_phase367_extract.py patches (classes 6-8) are
applied, and the duplicate compose/matches/extract/
replaceBetween registrations were removed from this
module (ext_compat217.py owns them).  fuzz_218.py now
reads 41 / 22 / 30 mismatches per seed -- 93 / 7,020,
down from 2,509 -- and every remaining mismatch is
outside classes 1-9: extract_between_bounds 81 (the
harness fallback case passes a char str,
extractBetween('aXbXc','a','c','Boundaries',"exclusive"),
but expects a string result; kind follows str, so the
char result is the documented one) and errors 12
(compose("%d","abc") succeeds through ext_compat217.py's
char-code conversion of text data; the harness expects
an error).  test_fuzz218.py is green.

Guard: test_fuzz218.py (green pins for the exact
ordinary contract and the five absent names;
TestCoreDefects218 one test per class above, green
since the coordinator patches).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]

    def err(fname, msg):
        raise EvalError(f"{fname}: {msg}")

    # ---------------- shared text helpers ----------------
    def items(fname, v):
        """(kind, shape, flat column-major texts or None)."""
        if isinstance(v, str):
            return "char", (1, 1), [v]
        if isinstance(v, StringArray):
            return "string", v.shape, v.flat_column_major()
        if isinstance(v, CellArray) and all(
                text_of(x) is not None
                or (isinstance(x, StringArray) and x.size == 1
                    and x.data[0][0] is None)
                for x in v.flat_column_major()):
            return "cell", v.shape, [
                text_of(x) for x in v.flat_column_major()]
        err(fname, "ورودی باید رشته، سلول رشته‌ها یا آرایهٔ "
                   "رشته باشد")

    def rebuild(kind, shape, flat):
        rows = [[flat[j * shape[0] + i]
                 for j in range(shape[1])]
                for i in range(shape[0])] if shape[0] else []
        if kind == "string":
            return StringArray(rows, ncols=shape[1])
        if kind == "cell":
            return CellArray(
                [[("" if x is None else x) for x in row]
                 for row in rows])
        return flat[0] if flat else ""

    # ---------------- strjust ----------------
    def strjust(it, a):
        if len(a) not in (1, 2):
            err("strjust", "یک یا دو ورودی می‌گیرد: "
                           "strjust(str, side)")
        side = "right"
        if len(a) == 2:
            side = text_of(a[1])
            if side is None or side.lower() not in (
                    "left", "right", "center"):
                err("strjust", "side یکی از 'left'، 'right'، "
                               "'center' است")
            side = side.lower()
        kind, shape, texts = items("strjust", a[0])
        out = []
        for t in texts:
            if t is None:
                out.append(None)
                continue
            core = t.strip(" \t\n\r\v\f")
            total = len(t) - len(core)
            if not core or total == 0:
                out.append(t)
            elif side == "right":
                out.append(" " * total + core)
            elif side == "left":
                out.append(core + " " * total)
            else:
                left = total // 2
                out.append(" " * left + core
                           + " " * (total - left))
        return rebuild(kind, shape, out)

    cat = "متن و رشته"
    return {
        "strjust": (strjust,
                    "newStr = strjust(str, side)\n"
                    "تراز متن با جابه‌جایی فاصله‌های موجود؛ side "
                    "یکی از 'left'، 'right' (پیش‌فرض)، 'center' "
                    "است.\nمثال: newStr = strjust('hi  ')",
                    (-2, 1), cat),
    }
