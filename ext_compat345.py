"""Plan-2 step 345 (Lane 1): distribution-fit argument
contract; defect D1 of fuzz342-fa.md (102 of 5682 elements)
REJECTED on the MathWorks documentation, plus the real
documented options-positional gaps on the same surface.

D1 claimed name-value forms on the eight core fits:
normfit(x,'Alpha',0.1), normfit(x,'Censoring',c),
wblfit(x,'Frequency',f).  MathWorks documents these
functions positionally only.  The normfit page lists exactly
normfit(x), normfit(x,alpha), normfit(x,alpha,censoring),
normfit(x,alpha,censoring,freq) and
normfit(x,alpha,censoring,freq,options) -- no Name-Value
Arguments section; the wblfit page (R2026b) and the gamfit
syntax are the same positional template.  Name-value
'Alpha'/'Censoring'/'Frequency'/'Options' is the documented
contract of mle (and fitdist), which Taraz already serves.
Implementing the catalogue form would invent a contract no
MATLAB script can use, so it is rejected: a text argument
after the data raises EvalError naming the documented
positional form and the mle alternative.  The quantities
behind the 102 elements (alpha, censoring, frequency) are
already exact through the positional form, witnessed
against scipy.stats and closed forms in test_compat345.py.

Documented gaps fixed here, same surface:
- wblfit(x,alpha,censoring,freq,options): the fifth
  positional options struct was rejected outright.
- betafit(x,alpha,options): the options struct was read as
  a censoring vector and rejected.
- normfit/expfit/gamfit/lognfit/evfit/raylfit silently
  ignored any fifth argument (5 and 'bogus' both passed);
  options is now validated as a statset struct or [].
Options fields (Display/TolFun/...) control the iterative
algorithm only; the estimates are unchanged, as in the core
fits that already accepted the argument.  Every other form
delegates to the captured original unchanged, including the
legacy wblfit(times,cens) vector form.

Invalid input raises EvalError, never a raw Python error.
No new builtin names.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    # name -> (documented positional signature, options index)
    FIVE = ("normfit", "expfit", "wblfit", "gamfit",
            "lognfit", "evfit", "raylfit")
    SIG = {name: f"{name}(x, alpha, censoring, freq, options)"
           for name in FIVE}
    SIG["betafit"] = "betafit(x, alpha, options)"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def is_empty(v):
        return isinstance(v, np.ndarray) and v.size == 0

    def check_options(name, v):
        if isinstance(v, StructArray) or is_empty(v):
            return
        err(name, "options ساختار statset یا [] است")

    def make(name):
        orig = ORIG[name]
        opt_index = 4 if name in FIVE else 2

        def run(it, a):
            a = list(a)
            for v in a[1:]:
                if text_of(v) is not None:
                    err(name,
                        "صورت نام‌مقدار در این تابع مستند نیست؛ "
                        f"صورت موقعیتی {SIG[name]} است و "
                        "نام‌مقدار 'Alpha' و 'Censoring' و "
                        "'Frequency' مال mle و fitdist است")
            if name == "betafit" and len(a) > 2 and not \
                    isinstance(a[2], StructArray):
                # legacy numeric censoring/frequency inputs
                # delegate unchanged; only a struct in the
                # documented options slot is handled here
                return orig(it, a)
            if len(a) > opt_index:
                check_options(name, a[opt_index])
                if len(a) > opt_index + 1:
                    err(name, f"{SIG[name]} می‌خواهد")
                if name in ("wblfit", "betafit"):
                    # core wblfit caps at four inputs and core
                    # betafit reads input three as censoring;
                    # the validated options struct is dropped
                    # before delegating.  The other six core
                    # fits already accept (and ignore) it.
                    a = a[:opt_index]
            return orig(it, a)

        return run

    def entry(name, note, arity=None):
        help_text = HELP.get(name, name)
        if note:
            help_text = help_text + "\n" + note
        return (make(name), help_text,
                arity if arity is not None
                else ARITY.get(name, (-1, 1)),
                CATEGORY.get(name, "آمار و احتمال"))

    note5 = ("صورت نام‌مقدار ('Alpha' و مانند آن) مستند نیست و "
             "خطاست؛ alpha و censoring و freq موقعیتی‌اند و "
             "options ساختار statset در جای پنجم است. "
             "نام‌مقدار مال mle و fitdist است.")
    return {
        **{name: entry(name, note5,
                       arity=(-5, ARITY[name][1])
                       if name == "wblfit" else None)
           for name in FIVE},
        "betafit": entry(
            "betafit",
            "صورت نام‌مقدار ('Alpha' و مانند آن) مستند نیست و "
            "خطاست؛ alpha موقعیتی است و options ساختار statset "
            "در جای سوم است. نام‌مقدار مال mle و fitdist است.",
            arity=(-3, ARITY["betafit"][1])),
    }
