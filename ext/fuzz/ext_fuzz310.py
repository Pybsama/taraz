"""Plan-2 step 310 (Lane 2): hypothesis-test + descriptive
statistics family fuzz.

Witness: fuzz310_scratch.py, seeds 310310/2718/42, 1,418
elementwise cases against SciPy and analytic references
adapted to the documented MathWorks contract (ttest/ttest2/
ztest Alpha/Tail/Dim and ci/stats, ranksum/signrank/signtest
exact and approximate, kstest CDF forms and tails, kstest2
asymptotic, lillietest/jbtest, chi2gof Edges/Expected,
anova1/anova2/kruskalwallis/friedman, vartest/vartest2/
vartestn TestTypes, skewness/kurtosis flags, trimmean flags,
geomean/harmmean/rms/iqr/mad, quantile/prctile Hazen
positions, corrcoef Rows/Alpha, partialcorr).  All thirty
listed names already existed; the one missing documented
name in the family built here is partialcorri (54 elements).
147 mismatches before this module, 93 after; the remainder
are core defects catalogued in fuzz310-fa.md, which an ext
module cannot override.

partialcorri(y, x) returns the sample linear partial
correlation coefficients between pairs of variables in y and
x, adjusting for the remaining variables in x;
partialcorri(y, x, z) first controls both x and y for z.
[rho, pval] also returns p-values from Student's t with
n - q - 2 degrees of freedom (q controlled variables).
Name-values: 'Type' 'Pearson' (default) / 'Spearman',
'Rows' 'all' (default, NaN propagates) / 'complete' /
'pairwise' (per y column: rows missing in x/z dropped,
valid entries of that y column kept), 'Tail' 'both'
(default) / 'right' / 'left'.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    rankdata = H["lazy_attr"]("scipy.stats", "rankdata")
    t_dist = H["lazy_attr"]("scipy.stats", "t")
    cat = "آمار و احتمال"

    def err(msg):
        raise EvalError(f"partialcorri: {msg}")

    def mat(v, what):
        a = np.asarray(v)
        if a.dtype == object or np.iscomplexobj(a):
            err(f"{what} ماتریس حقیقی است")
        a = np.asarray(a, dtype=float)
        if a.ndim == 1:
            a = a.reshape(-1, 1)
        if a.ndim != 2 or a.size == 0:
            err(f"{what} ماتریس دوبعدی ناتهی است")
        return a

    def partialcorri(it, a):
        if len(a) < 2:
            err("دو یا سه ورودی می‌خواهد: rho = partialcorri(y, x) "
                "یا partialcorri(y, x, z)")
        y = mat(a[0], "y")
        x = mat(a[1], "x")
        rest = list(a[2:])
        z = None
        if rest and text_of(rest[0]) is None:
            z = mat(rest.pop(0), "z")
        if len(rest) % 2:
            err("گزینه‌ها جفت نام-مقدارند: 'Type', 'Spearman'")
        typ, rows, tail = "pearson", "all", "both"
        for i in range(0, len(rest), 2):
            name = text_of(rest[i])
            val = text_of(rest[i + 1])
            if name is None or val is None:
                err("گزینه‌ها جفت نام-مقدار رشته‌ای‌اند")
            key, v = name.strip().lower(), val.strip().lower()
            if key == "type" and v in ("pearson", "spearman"):
                typ = v
            elif key == "rows" and v in ("all", "complete",
                                         "pairwise"):
                rows = v
            elif key == "tail" and v in ("both", "right", "left"):
                tail = v
            else:
                err(f"گزینهٔ '{name}' با مقدار '{val}' شناخته نیست؛ "
                    "Type و Rows و Tail")
        n = y.shape[0]
        if x.shape[0] != n or (z is not None and z.shape[0] != n):
            err("y و x و z شمار سطر یکسان می‌خواهند")
        if z is None:
            z = np.empty((n, 0))

        def ranks(m):
            if m.shape[1] == 0:
                return m
            return np.apply_along_axis(
                lambda c: rankdata(c), 0, m)

        rho = np.full((y.shape[1], x.shape[1]), np.nan)
        pval = np.full_like(rho, np.nan)
        for i in range(y.shape[1]):
            for j in range(x.shape[1]):
                others = [x[:, k] for k in range(x.shape[1])
                          if k != j]
                others += [z[:, k] for k in range(z.shape[1])]
                ctrl = (np.column_stack(others) if others
                        else np.empty((n, 0)))
                cols = np.column_stack([y[:, i], x[:, j], ctrl])
                if rows == "complete":
                    keep = ~np.isnan(
                        np.column_stack([y, x, z])).any(1)
                elif rows == "pairwise":
                    keep = ~np.isnan(cols).any(1)
                else:
                    keep = np.ones(n, bool)
                    if np.isnan(cols).any():
                        continue
                c = cols[keep]
                if typ == "spearman":
                    c = ranks(c)
                nn = c.shape[0]
                q = ctrl.shape[1]
                df = nn - q - 2
                if df <= 0:
                    continue
                Za = np.column_stack([np.ones(nn), c[:, 2:]])
                ry = c[:, 0] - Za @ np.linalg.lstsq(
                    Za, c[:, 0], rcond=None)[0]
                rx = c[:, 1] - Za @ np.linalg.lstsq(
                    Za, c[:, 1], rcond=None)[0]
                denom = np.sqrt((ry @ ry) * (rx @ rx))
                if denom == 0:
                    continue
                r = float(np.clip((ry @ rx) / denom, -1.0, 1.0))
                rho[i, j] = r
                if abs(r) >= 1.0:
                    pval[i, j] = 0.0 if tail != "left" or r < 0 \
                        else 1.0
                    if tail == "right" and r < 0:
                        pval[i, j] = 1.0
                else:
                    tstat = r * np.sqrt(df / (1 - r * r))
                    if tail == "right":
                        pval[i, j] = t_dist.sf(tstat, df)
                    elif tail == "left":
                        pval[i, j] = t_dist.cdf(tstat, df)
                    else:
                        pval[i, j] = 2 * t_dist.sf(abs(tstat), df)
        return multi_out(it, [rho, pval])

    return {
        "partialcorri": (
            partialcorri,
            "rho = partialcorri(y, x)  یا  [rho, pval] = "
            "partialcorri(y, x, z, 'Type', 'Spearman', "
            "'Rows', 'complete', 'Tail', 'both')\n"
            "همبستگی جزئی جفت‌های y و x با تعدیل نسبت به بقیهٔ "
            "متغیرهای x (و با z، پس از کنترل هر دو نسبت به z)؛ "
            "pval از توزیع t با n-q-2 درجهٔ آزادی است.\n"
            "مثال: rho = partialcorri([1;2;3;4;5], "
            "[2 1;1 3;4 2;3 5;6 4])",
            (-1, 2), cat),
    }
