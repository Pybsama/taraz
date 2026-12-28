"""Plan-2 step 289 (Lane 1): sort-family CLI multi-output defect.

Witness: step 288 recorded "[s, idx] = sort(rho, 'descend')
errors" (samples/ie-course/jackson.m workaround).  The defect
is not in the sort contract -- direction, dim,
MissingPlacement, complex ordering, stable ties, sortrows
signed specs and issorted/issortedrows all match the
documented MathWorks contract in import mode (pinned in
test_compat289).  It reproduces only through the CLI
(python3 mr.py file.m / -e): ext_compat262 overrides sort
(and find) and delegates to the original captured from
`import mr`; when mr.py runs as __main__, that import is a
second module instance.  Two failure shapes follow:
(1) the delegated MultiOut carries the second instance's
class and the massign isinstance check in __main__ rejects
it as "not enough outputs" (numeric sort, find);
(2) isinstance checks inside the delegated original fail for
__main__-created values, so sort of cellstr / string /
datetime / categorical / duration errors outright, single-
or multi-output.

Fix, expressed in the ext mechanism: numeric, char and
sparse sort (and find) delegate with a shimmed nout and the
outputs are rewrapped with this registering instance's
multi_out; grid-backed (string/datetime/duration/
categorical) and cellstr sort are computed here by duck
typing (data/shape/_spawn), replicating the core ordering:
missing (None/NaN) placement auto = last ascending, first
descending, 'first'/'last' pinned; categorical by category
order; stable ties in both directions.

Root note for the coordinator: the general form of this
defect (any ext override delegating to an original captured
from `import mr` under the CLI) belongs in mr.py -- e.g.
aliasing sys.modules['mr'] to __main__ before
_load_extensions, or duck-typed MultiOut/isinstance checks.
Not done here: the step brief reserves mr.py, and this
module closes the sort family (plus find, same class) with
a witness.  sort(table) still delegates and keeps shape (2)
under the CLI; sortrows(table) is not overridden and works.
"""
import copy
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def shim(it, nout):
        c = copy.copy(it)
        c._nout_stack = [nout]
        return c

    def nout_of(it):
        stack = getattr(it, "_nout_stack", [1])
        return stack[-1] if stack else 1

    def parse_options(args):
        dim, descend, missing = None, False, "auto"
        i = 0
        while i < len(args):
            arg = args[i]
            text = text_of(arg)
            if text is not None:
                flag = text.strip().lower()
                if flag in ("ascend", "descend"):
                    descend = flag == "descend"
                elif flag in ("missingplacement",
                              "comparisonmethod"):
                    value = text_of(args[i + 1]) \
                        if i + 1 < len(args) else None
                    allowed = ("auto", "first", "last") \
                        if flag == "missingplacement" \
                        else ("auto", "real", "abs")
                    if value is None or value.strip().lower() \
                            not in allowed:
                        raise EvalError(
                            f"sort: '{flag}' مقدار نامعتبر دارد")
                    if flag == "missingplacement":
                        missing = value.strip().lower()
                    i += 1
                else:
                    raise EvalError(
                        f"sort: گزینهٔ ناشناخته {arg!r}")
            elif dim is None and type(arg) is np.ndarray \
                    and arg.size == 1:
                dim = float(arg.item())
                if not math.isfinite(dim) or dim != int(dim) \
                        or dim < 1:
                    raise EvalError(
                        "sort: dim باید عدد صحیح مثبت باشد")
                dim = int(dim)
            else:
                raise EvalError("sort: ورودی اضافی نامعتبر")
            i += 1
        return dim, descend, missing

    def grid_sort(it, v, args, is_cell):
        dim, descend, missing = parse_options(args)
        rows, cols = v.shape
        if is_cell:
            flat = [x for row in v.data for x in row]
            if not all(isinstance(x, str) for x in flat):
                raise EvalError(
                    "sort: سلول‌آرایه فقط وقتی رشته‌ها را نگه "
                    "دارد مرتب می‌شود؛ خانهٔ غیررشته‌ای دارد")
        use_dim = dim if dim is not None else (1 if rows != 1 else 2)
        cats = getattr(v, "cats", None)

        def sort_val(x):
            if cats is not None:
                return cats.index(x) if x in cats else len(cats)
            return x

        def is_missing(x):
            return x is None or (isinstance(x, float)
                                 and math.isnan(x))

        def order_of(vals):
            first = missing == "first" or \
                (missing == "auto" and descend)
            present = [i for i, x in enumerate(vals)
                       if not is_missing(x)]
            absent = [i for i, x in enumerate(vals)
                      if is_missing(x)]
            present.sort(key=lambda i: sort_val(vals[i]),
                         reverse=descend)
            return absent + present if first \
                else present + absent

        grid = [list(row) for row in v.data]
        index = [[1.0] * cols for _ in range(rows)]
        if use_dim == 1:
            for j in range(cols):
                order = order_of([grid[i][j] for i in range(rows)])
                column = [grid[i][j] for i in order]
                for i in range(rows):
                    grid[i][j] = column[i]
                    index[i][j] = float(order[i] + 1)
        elif use_dim == 2:
            for i in range(rows):
                order = order_of(grid[i])
                grid[i] = [grid[i][j] for j in order]
                index[i] = [float(j + 1) for j in order]
        # use_dim > 2: unchanged, index ones (core contract)
        if is_cell:
            out = type(v)(grid, ncols=cols)
        else:
            out = v._spawn(grid)
        idx = np.array(index).reshape(rows, cols) \
            if rows * cols else np.empty((rows, cols))
        return multi_out(it, [out, idx])

    SparseArray = H["SparseArray"]

    def sort(it, a):
        a = list(a)
        if a and type(a[0]).__name__ == "SparseArray":
            # Delegate dense and rewrap storage here: under the
            # CLI the sparse value may carry the second
            # instance's class, so ext_compat262's isinstance
            # storage check misses it and B comes back dense.
            dense = [a[0].full()] + a[1:]
            nout = nout_of(it)
            if nout <= 1:
                out = ORIG["sort"](it, dense)
                return SparseArray(out) \
                    if isinstance(out, np.ndarray) else out
            outs = list(ORIG["sort"](shim(it, 2), dense))
            if isinstance(outs[0], np.ndarray):
                outs[0] = SparseArray(outs[0])
            return multi_out(it, outs[:2])
        if a:
            v = a[0]
            is_grid = hasattr(v, "_spawn") \
                and isinstance(getattr(v, "data", None), list)
            is_cell = type(v).__name__ == "CellArray" \
                and isinstance(getattr(v, "data", None), list)
            if is_grid or is_cell:
                return grid_sort(it, v, a[1:], is_cell)
        nout = nout_of(it)
        if nout <= 1:
            return ORIG["sort"](it, a)
        outs = list(ORIG["sort"](shim(it, 2), a))
        return multi_out(it, outs[:2])

    def find(it, a):
        a = list(a)
        nout = nout_of(it)
        if nout <= 1:
            return ORIG["find"](it, a)
        want = min(nout, 3)
        outs = list(ORIG["find"](shim(it, want), a))
        return multi_out(it, outs[:want])

    entries = {
        "sort": (sort, (-1, 2)),
        "find": (find, (-1, 3)),
    }
    return {name: (fn, HELP.get(name, name), arity,
                   CATEGORY.get(name, "مرتب‌سازی و جست‌وجو"))
            for name, (fn, arity) in entries.items()}
