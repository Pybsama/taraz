"""Plan-2 step 373 (Lane 1): empty-result shapes of the
character predicates, fuzz366 D7 residue.

isletter(''), isspace('') and isstrprop('','cntrl') returned a
1x0 logical row; '' is a 0x0 char array in MATLAB, so the
documented same-size logical result is 0x0.  Only the empty
char input is reshaped here; every other input delegates to
the step-225 implementation unchanged (including the
ForceCellOutput cell form, whose single cell then holds the
0x0 logical).  The sibling D7 shapes live in the core:
strfind with no hit is [] (0x0) and regexp 'match'/'tokens'
with no match is a 1x0 cell.

No new builtin names.
"""


def register(H):
    np = H["np"]
    CellArray = H["CellArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def wrap(name):
        orig = ORIG[name]

        def run(it, args):
            result = orig(it, args)
            if args and type(args[0]) is str and args[0] == "":
                if type(result) is np.ndarray \
                        and result.shape == (1, 0):
                    return np.empty((0, 0), dtype=bool)
                if isinstance(result, CellArray) \
                        and result.shape == (1, 1):
                    inner = result.data[0][0]
                    if type(inner) is np.ndarray \
                            and inner.shape == (1, 0):
                        return CellArray(
                            [[np.empty((0, 0), dtype=bool)]])
            return result
        return run

    def entry(name):
        return (wrap(name), HELP[name], ARITY[name],
                CATEGORY.get(name, "رشته و چاپ"))

    return {name: entry(name)
            for name in ("isletter", "isspace", "isstrprop")}
