"""Plan-2 step 229 (Lane 1): cdf/pdf family inventory
and the genuinely missing names.

Inventory (2026-12-24, registration grep over mr.py and
ext_*.py, BUILTINS entries checked): of the 52 names
probed -- bino{pdf,cdf,inv,stat}, norm/poiss/exp/t/
chi2/f/unif/gam/beta/logn/hyge/geo/nbin/rayl/ev
{pdf,cdf,inv}, weib{pdf,cdf,inv} -- 48 already exist
as core builtins in mr.py (binocdf included: the
step-224 backlog item said "binomcdf", which is not a
MATLAB name; MathWorks spells it binocdf and it has
been present since phase 53, 'upper' since step 125).
Missing were exactly four: binostat and
weibpdf/weibcdf/weibinv.  MathWorks spells the
Weibull family wblpdf/wblcdf/wblinv (all present in
mr.py); the weib* spellings are registered here as
aliases with the identical contract so scripts using
that spelling run, and the help text says so.

Contract followed (MathWorks binostat / wblpdf /
wblcdf / wblinv pages):
- binostat(n,p) -> [mean, variance] = [n*p, n*p*(1-p)],
  n and p broadcast element-wise; a single output is
  the mean.  Invalid parameters (n negative or
  non-integer, p outside [0,1], NaN) give NaN in both
  outputs, element-wise -- the documented stat-family
  behaviour, unlike the older core pdf/cdf builtins
  which raise on invalid parameters (recorded as a
  deviation of the existing code, not changed here).
- weibpdf(x,a,b) / weibcdf(x,a,b[,'upper']) /
  weibinv(p,a,b): Weibull scale a > 0, shape b > 0,
  support x >= 0, all inputs broadcast.  pdf is 0 for
  x < 0 and at x = 0 is Inf (b < 1), 1/a (b = 1) or 0
  (b > 1); cdf is 0 for x <= 0, 'upper' gives
  P(X > x); inv(0) = 0 and inv(1) = Inf.  Invalid
  parameters, p outside [0,1] and NaN inputs give NaN
  element-wise.

Witness: test_compat229.py -- values against
scipy.stats (binom / weibull_min with c=b, scale=a;
scipy's shape/scale order differs from MATLAB's
scale/shape order, the one place the two contracts
diverge in spelling), 'upper', broadcasting, NaN and
edge cases.  Builtins +4.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    CAT = "آمار و احتمال"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def broadcast(name, args):
        mats = []
        for v in args:
            a = as_array(v)
            if isinstance(a, str) or a.dtype == object:
                err(name, "ورودی‌ها عددی و حقیقی‌اند")
            if np.iscomplexobj(a):
                err(name, "ورودی‌ها حقیقی‌اند")
            mats.append(np.asarray(a, dtype=float))
        try:
            shape = np.broadcast_shapes(
                *[m.shape for m in mats])
        except ValueError:
            err(name, "ابعاد ورودی‌ها با هم نمی‌خواند")
        return [np.broadcast_to(m, shape).astype(float)
                for m in mats]

    # ---------- binostat ----------
    def binostat(it, args):
        if len(args) != 2:
            err("binostat",
                "[mean, variance] = binostat(n, p)")
        n, p = broadcast("binostat", args)
        ok = np.isfinite(n) & (n >= 0) \
            & (n == np.floor(n)) \
            & (p >= 0) & (p <= 1)
        mean = np.where(ok, n * p, np.nan)
        var = np.where(ok, n * p * (1 - p), np.nan)
        return multi_out(it, [mean, var])

    # ---------- weibpdf / weibcdf / weibinv ----------
    def _weib(kind):
        name = f"weib{kind}"

        def run(it, args):
            upper = False
            if kind == "cdf" and len(args) == 4:
                text = text_of(args[3])
                if text is None \
                        or text.strip().lower() != "upper":
                    err(name, "تنها گزینهٔ شناخته‌شده "
                              "'upper' است")
                upper = True
                args = args[:3]
            if len(args) != 3:
                err(name, f"y = {name}(x, a, b)" if kind
                    != "inv" else
                    "x = weibinv(p, a, b)")
            x, a, b = broadcast(name, args)
            valid = (a > 0) & (b > 0) \
                & np.isfinite(a) & np.isfinite(b)
            out = np.full(x.shape, np.nan)
            if kind == "pdf":
                ok = valid & (x > 0)
                if np.any(ok):
                    with np.errstate(over="ignore",
                                     invalid="ignore",
                                     divide="ignore"):
                        t = (x[ok] / a[ok]) ** b[ok]
                        out[ok] = np.exp(
                            np.log(b[ok]) - np.log(a[ok])
                            + (b[ok] - 1)
                            * (np.log(x[ok])
                               - np.log(a[ok]))
                            - t)
                zero = valid & (x == 0)
                out[zero & (b < 1)] = np.inf
                out[zero & (b == 1)] = \
                    1.0 / a[zero & (b == 1)]
                out[zero & (b > 1)] = 0.0
                out[valid & (x < 0)] = 0.0
                return out
            if kind == "cdf":
                ok = valid & (x > 0)
                if np.any(ok):
                    with np.errstate(over="ignore",
                                     invalid="ignore"):
                        arg = -((x[ok] / a[ok]) ** b[ok])
                    out[ok] = np.exp(arg) if upper \
                        else -np.expm1(arg)
                out[valid & (x <= 0)] = 1.0 if upper \
                    else 0.0
                return out
            # inv: x is the probability
            ok = valid & (x > 0) & (x < 1)
            if np.any(ok):
                out[ok] = a[ok] * (
                    -np.log1p(-x[ok])) ** (1.0 / b[ok])
            out[valid & (x == 0)] = 0.0
            out[valid & (x == 1)] = np.inf
            return out
        return run

    return {
        "binostat": (
            binostat,
            "[mean, variance] = binostat(n, p)\n"
            "میانگین و واریانس توزیع دوجمله‌ای: "
            "mean = n*p و variance = n*p*(1-p)؛ n و p "
            "عنصربه‌عنصر پخش می‌شوند و پارامتر نامعتبر "
            "(n منفی یا غیرصحیح، p بیرون از [0,1]) "
            "در هر دو خروجی NaN می‌دهد. خروجی تنها، "
            "میانگین است.\n"
            "مثال: [m, v] = binostat(10, 0.3)",
            (2, 2), CAT),
        "weibpdf": (
            _weib("pdf"),
            "y = weibpdf(x, a, b)\n"
            "چگالی وایبول با مقیاس a و شکل b (نام "
            "متلبی آن wblpdf است؛ این نام مستعار با "
            "همان قرارداد است). برای x<0 صفر و پارامتر "
            "نامعتبر NaN می‌دهد.\n"
            "مثال: y = weibpdf(1.5, 3, 2)",
            (3, 1), CAT),
        "weibcdf": (
            _weib("cdf"),
            "y = weibcdf(x, a, b)  یا  "
            "weibcdf(x, a, b, 'upper')\n"
            "توزیع تجمعی وایبول با مقیاس a و شکل b "
            "(نام متلبی آن wblcdf است؛ این نام مستعار "
            "با همان قرارداد است)؛ 'upper' دنبالهٔ "
            "بالا P(X > x) را می‌دهد و پارامتر نامعتبر "
            "NaN می‌دهد.\n"
            "مثال: y = weibcdf(1000, 1200, 2)",
            (-1, 1), CAT),
        "weibinv": (
            _weib("inv"),
            "x = weibinv(p, a, b)\n"
            "چندک وایبول با مقیاس a و شکل b (نام "
            "متلبی آن wblinv است؛ این نام مستعار با "
            "همان قرارداد است)؛ weibinv(0,a,b) صفر و "
            "weibinv(1,a,b) بی‌نهایت است و p بیرون از "
            "[0,1] یا پارامتر نامعتبر NaN می‌دهد.\n"
            "مثال: x = weibinv(0.5, 3, 2)",
            (3, 1), CAT),
    }
