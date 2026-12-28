"""Plan-2 step 277 (Lane 1): closes fuzz274 defects D1 and D2.

D1: MathWorks order for the GEV family is gevpdf(x,k,sigma,mu),
gevcdf(x,k,sigma,mu[,'upper']) and gevrnd(k,sigma,mu,...); Taraz
read (x,k,mu,sigma), silently swapping scale and location (and
erroring on gevpdf(0,0,1,0)).  The overrides below swap the two
arguments back before delegating to the captured original, whose
formulae are exact.  gevinv(p,k,mu,sigma) already follows its own
documented MathWorks order and is NOT swapped; gevfit parmhat was
verified to already be [k, sigma, mu] (seeded recovery in
test_compat277).

D2: MathWorks distribution functions return NaN elementwise for
out-of-range parameters (and for an inv probability outside
[0,1]); valid elements of the same call still compute.  Taraz
raised EvalError for the whole call.  Each override broadcasts
x and the parameters, computes the documented validity mask,
delegates unchanged when every element is valid (exact behaviour
and rng stream preserved), and otherwise replaces the invalid
elements' parameters with safe values, delegates, and writes NaN
over the invalid elements.  Arity, type, dimension and option
errors still raise exactly as before.  Covered: pdf/cdf/inv/rnd
for norm, logn, ev, gev, gp, beta, gam, exp, chi2, t, f, wbl,
weib, rayl, unif, bino, poiss, geo, nbin, hyge, unid, nct, ncx2,
ncf, plus frnd and trnd.  chi2rnd does not exist in Taraz and is
left catalogued, not invented here.

Witness: fuzz274_scratch.py, 441/12783 mismatches before
(gevpdf 60 + gevcdf 60 + invalid-param 27, per seed), 0 after;
guard test_compat277 (7 of 8 methods red before).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title

    def is_int(v):
        return (v >= 0) & (v == np.floor(v)) & np.isfinite(v)

    # family -> (nparams, defaults or None, valid(pars), safe values)
    # Parameter order here is the ORIGINAL builtin's order; the gev
    # wrappers swap MathWorks (k,sigma,mu) into it first.  Defaults
    # apply to pdf/cdf/inv only (rnd always takes its parameters).
    FAM = {
        "norm": (2, [0.0, 1.0],
                 lambda p: (p[1] > 0) & ~np.isnan(p[0]), [0.0, 1.0]),
        "logn": (2, [0.0, 1.0],
                 lambda p: (p[1] > 0) & ~np.isnan(p[0]), [0.0, 1.0]),
        "ev": (2, [0.0, 1.0],
               lambda p: (p[1] > 0) & ~np.isnan(p[0]), [0.0, 1.0]),
        "gev": (3, None,
                lambda p: (p[2] > 0) & ~np.isnan(p[0])
                & ~np.isnan(p[1]), [0.0, 0.0, 1.0]),
        "gp": (3, [None, None, 0.0],
               lambda p: (p[1] > 0) & ~np.isnan(p[0])
               & ~np.isnan(p[2]), [0.0, 1.0, 0.0]),
        "beta": (2, None, lambda p: (p[0] > 0) & (p[1] > 0),
                 [1.0, 1.0]),
        "gam": (2, None, lambda p: (p[0] > 0) & (p[1] > 0),
                [1.0, 1.0]),
        "exp": (1, [1.0], lambda p: p[0] > 0, [1.0]),
        "chi2": (1, [1.0], lambda p: p[0] > 0, [1.0]),
        "t": (1, [1.0], lambda p: p[0] > 0, [1.0]),
        "f": (2, [1.0, 1.0], lambda p: (p[0] > 0) & (p[1] > 0),
              [1.0, 1.0]),
        "wbl": (2, None, lambda p: (p[0] > 0) & (p[1] > 0),
                [1.0, 1.0]),
        "weib": (2, None, lambda p: (p[0] > 0) & (p[1] > 0),
                 [1.0, 1.0]),
        "rayl": (1, None, lambda p: p[0] > 0, [1.0]),
        "unif": (2, [0.0, 1.0], lambda p: p[1] > p[0], [0.0, 1.0]),
        "bino": (2, None,
                 lambda p: is_int(p[0]) & (p[1] >= 0) & (p[1] <= 1),
                 [0.0, 0.5]),
        "poiss": (1, [1.0], lambda p: p[0] > 0, [1.0]),
        "geo": (1, None, lambda p: (p[0] > 0) & (p[0] <= 1), [0.5]),
        "nbin": (2, None,
                 lambda p: (p[0] > 0) & (p[1] > 0) & (p[1] <= 1),
                 [1.0, 0.5]),
        "hyge": (3, None,
                 lambda p: is_int(p[0]) & is_int(p[1]) & is_int(p[2])
                 & (p[1] <= p[0]) & (p[2] <= p[0]),
                 [0.0, 0.0, 0.0]),
        "unid": (1, None,
                 lambda p: (p[0] >= 1) & (p[0] == np.floor(p[0]))
                 & np.isfinite(p[0]), [1.0]),
        "nct": (2, None,
                lambda p: (p[0] > 0) & ~np.isnan(p[1]), [1.0, 0.0]),
        # safe delta is 1, not 0: scipy's ncf/ncx2 pdf overflows
        # on an array element with nc=0
        "ncx2": (2, None, lambda p: (p[0] > 0) & (p[1] >= 0),
                 [1.0, 1.0]),
        "ncf": (3, None,
                lambda p: (p[0] > 0) & (p[1] > 0) & (p[2] >= 0),
                [1.0, 1.0, 1.0]),
    }

    def numeric(v):
        """float ndarray, or None when the original must judge it
        (text, complex, non-numeric): delegation keeps its error."""
        if H["text_of"](v) is not None:
            return None
        try:
            a = np.asarray(H["as_array"](v))
        except EvalError:
            return None
        if np.iscomplexobj(a) or a.dtype == object:
            return None
        try:
            return a.astype(float)
        except (TypeError, ValueError):
            return None

    def broadcast(mats):
        try:
            shape = np.broadcast_shapes(*[m.shape for m in mats])
        except ValueError:
            return None
        return [np.broadcast_to(m, shape).astype(float).copy()
                for m in mats]

    def sanitize(pars, valid, safe):
        return [np.where(valid, p, s) for p, s in zip(pars, safe)]

    def make_pdf_cdf_inv(family, kind):
        name = family + kind
        orig = ORIG[name]
        nparams, defaults, valid_fn, safe = FAM[family]

        def run(it, a):
            a = list(a)
            # D1: gevpdf/gevcdf MathWorks (x,k,sigma,mu) -> the
            # original's (x,k,mu,sigma).  gevinv is not swapped.
            if family == "gev" and kind in ("pdf", "cdf") \
                    and len(a) >= 4:
                a[2], a[3] = a[3], a[2]
            upper = []
            body = a
            if kind == "cdf" and len(a) >= 2 \
                    and H["text_of"](a[-1]) is not None:
                body, upper = a[:-1], a[-1:]
            if defaults is None:
                if len(body) != 1 + nparams:
                    return orig(it, a)
                given = nparams
            else:
                # gp theta alone is optional; its k/sigma are not
                lo = 1 + sum(d is None for d in defaults)
                if not lo <= len(body) <= 1 + nparams:
                    return orig(it, a)
                given = len(body) - 1
            mats = [numeric(v) for v in body]
            if any(m is None for m in mats) \
                    or any(m.size == 0 for m in mats):
                return orig(it, a)
            for i in range(given, nparams):
                mats.append(np.array([[float(defaults[i])]]))
            bc = broadcast(mats)
            if bc is None:
                return orig(it, a)
            x, pars = bc[0], bc[1:]
            valid = valid_fn(pars) & ~np.isnan(x)
            if kind == "inv":
                valid = valid & (x >= 0) & (x <= 1)
            if np.all(valid):
                return orig(it, a)
            xs = np.where(valid, x, 0.5 if kind == "inv" else 0.0)
            out = np.asarray(
                orig(it, [xs] + sanitize(pars, valid, safe) + upper),
                dtype=float).copy()
            out[~valid] = np.nan
            return out
        return run

    def make_rnd(family, name=None):
        name = name or (family + "rnd")
        orig = ORIG[name]
        if name == "frnd":
            nparams, valid_fn, safe = 2, FAM["f"][2], FAM["f"][3]
        elif name == "trnd":
            nparams, valid_fn, safe = 1, FAM["t"][2], FAM["t"][3]
        else:
            nparams, _, valid_fn, safe = FAM[family]

        def run(it, a):
            a = list(a)
            # D1: gevrnd MathWorks (k,sigma,mu,...) -> (k,mu,sigma)
            if family == "gev" and len(a) >= 3:
                a[1], a[2] = a[2], a[1]
            if len(a) < nparams:
                return orig(it, a)
            mats = [numeric(v) for v in a[:nparams]]
            rest = a[nparams:]
            if any(m is None for m in mats) \
                    or any(m.size == 0 for m in mats):
                return orig(it, a)
            if not rest:
                bc = broadcast(mats)
                if bc is None:
                    return orig(it, a)
                valid = valid_fn(bc)
                if np.all(valid) and family not in ("bino", "hyge"):
                    return orig(it, a)
                pars = sanitize(bc, valid, safe)
                if family == "bino":
                    # _rnd_builtin re-casts parameters to float and
                    # numpy binomial rejects float n, so no-size
                    # binornd crashed with TypeError before this;
                    # draw directly on the interpreter stream
                    out = it._rng.binomial(
                        pars[0].astype(np.int64), pars[1]
                    ).astype(float)
                elif family == "hyge":
                    m, k, n = (p.astype(np.int64) for p in pars)
                    out = it._rng.hypergeometric(
                        k, m - k, n).astype(float)
                else:
                    out = np.asarray(orig(it, pars),
                                     dtype=float).copy()
                out[~valid] = np.nan
                return out
            # size form: parameters are scalars (trnd alone also
            # broadcasts an array nu onto the requested size)
            try:
                shape = _mr._matlab_shape(
                    _mr._rand_size(name, rest))
            except EvalError:
                return orig(it, a)
            if all(m.size == 1 for m in mats):
                pars = [np.full(shape, float(m.ravel()[0]))
                        for m in mats]
                if np.all(valid_fn(pars)):
                    return orig(it, a)
                return np.full(shape, np.nan)
            if name == "trnd":
                bc = broadcast([mats[0], np.empty(shape)])
                if bc is None:
                    return orig(it, a)
                nu = bc[0]
                valid = valid_fn([nu])
                if np.all(valid):
                    return orig(it, a)
                out = np.asarray(
                    orig(it, sanitize([nu], valid, safe)),
                    dtype=float).copy()
                out[~valid] = np.nan
                return out
            return orig(it, a)
        return run

    S = {}

    def add(name, fn, help_text=None):
        S[name] = (fn, help_text or HELP[name], ARITY[name],
                   CATEGORY[name])

    for family in FAM:
        for kind in ("pdf", "cdf", "inv"):
            if family + kind in ORIG:
                add(family + kind, make_pdf_cdf_inv(family, kind))
        if family + "rnd" in ORIG:
            add(family + "rnd", make_rnd(family))
    add("frnd", make_rnd("f", "frnd"))
    add("trnd", make_rnd("t", "trnd"))

    # D1 help: MathWorks argument order for the three swapped
    # names (gevinv help already states its own order).
    S["gevpdf"] = (S["gevpdf"][0],
                   "y = gevpdf(x, k, sigma, mu)\n"
                   "چگالی مقدار حدی تعمیم‌یافته با شکل k و مقیاس "
                   "sigma و مکان mu؛ k=0 گامبل بیشینه‌هاست و "
                   "تکیه‌گاه در mu-sigma/k پایان می‌یابد (k مثبت "
                   "کف و k منفی سقف). پارامتر نامعتبر NaN می‌دهد.\n"
                   "مثال: y = gevpdf(1, 0.1, 1, 0)",
                   ARITY["gevpdf"], CATEGORY["gevpdf"])
    S["gevcdf"] = (S["gevcdf"][0],
                   "y = gevcdf(x, k, sigma, mu)  یا  "
                   "y = gevcdf(x, k, sigma, mu, 'upper')\n"
                   "توزیع تجمعی مقدار حدی تعمیم‌یافته: "
                   "exp(-(1+k*(x-mu)/sigma)^(-1/k)) و برای k=0 "
                   "برابر exp(-exp(-(x-mu)/sigma))؛ مدل "
                   "بیشینه‌های سالانهٔ سیل و باد. پارامتر نامعتبر "
                   "NaN می‌دهد.\n"
                   "مثال: y = gevcdf(1, 0, 2, 1)",
                   ARITY["gevcdf"], CATEGORY["gevcdf"])
    S["gevrnd"] = (S["gevrnd"][0],
                   "X = gevrnd(k, sigma, mu)  یا  "
                   "X = gevrnd(k, sigma, mu, m, n)\n"
                   "نمونهٔ مقدار حدی تعمیم‌یافته از جریان rng، "
                   "درون تکیه‌گاه؛ پارامتر نامعتبر NaN می‌دهد.\n"
                   "مثال: X = gevrnd(0.1, 1, 0, 1, 5)",
                   ARITY["gevrnd"], CATEGORY["gevrnd"])
    return S
