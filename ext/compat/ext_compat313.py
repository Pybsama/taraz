"""Plan-2 step 313 (Lane 1): stats-test defects D1-D8 from
fuzz310-fa.md (93 mismatches / 1,418 elements after
ext_fuzz310, exactly these eight classes).

D1  anova2 reps=1 returned a third NaN element in p.  The
    wrapper delegates to core and trims p to the documented
    [p_column p_row]; reps>1 keeps all three.
D2  anova2 rejected the documented displayopt third input.
    Accepted ('on'/'off', silent like core anova1/friedman).
D3  friedman rejected reps>1.  Implemented: ranks within
    each block of reps rows, Q from the column rank sums
    with tie correction (equivalently SS_columns of the
    rank ANOVA over sigmasq = c*reps*(reps*c+1)/12, the
    Octave/MATLAB algorithm; verified on the published
    popcorn example, Chi-sq 13.7586), tbl with Interaction
    row, stats meanranks/n/sigma in core's field shape
    (sigma generalised as sqrt(blocks*sigmasq), matching
    core's reps=1 sigma).  reps=1 delegates untouched.
D4  kstest2 rejected the documented 'Exact' name-value.
    'off' delegates (asymptotic default); 'on' keeps core's
    ksstat and replaces p with the exact two-sample KS
    p-value (SciPy ks_2samp method='exact'; Tail larger/
    smaller map to greater/less), h recomputed at Alpha.
D5  lillietest rejected the positional (x,alpha,distr,
    mctol) signature and the long 'Distribution' names
    'normal'/'exponential'/'extreme value'.  Both are
    translated to core's name-value form.
D6  partialcorr rejected the (X,Z) form and the Type/Rows/
    Tail options, and core (X) had no pval output.  All
    documented forms are computed by residual regression
    ((X) controls for the remaining columns, (X,Z) and
    (x,y,Z) control for Z), pval from Student's t with
    n-q-2 df; the core third output struct (dof/n/
    nConditioning) is preserved.
D7  ttest with 'Dim',2 returned row h/p (values right).
    Outputs are transposed to the documented column
    orientation (ci m-by-2, stats fields column); the same
    defect in ttest2/ztest/vartest/vartest2 is fixed the
    same way.  Dim=1 and no-Dim delegate untouched.
D8  vartestn rejected 'Bartlett' and defaulted to
    LeveneAbsolute; the documented default TestType is
    'Bartlett'.  Bartlett is computed (SciPy) with stats
    chisqstat/df (plus core's groups field) and becomes
    the default for matrix and group forms; explicit
    Levene-family TestTypes delegate untouched.

Help/category/arity re-registered verbatim for every name,
so the builtin count is unchanged.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    rankdata = H["lazy_attr"]("scipy.stats", "rankdata")
    chi2_dist = H["lazy_attr"]("scipy.stats", "chi2")
    t_dist = H["lazy_attr"]("scipy.stats", "t")
    ks_2samp = H["lazy_attr"]("scipy.stats", "ks_2samp")
    bartlett = H["lazy_attr"]("scipy.stats", "bartlett")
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

    def call_orig(name, it, args, nout):
        it._nout_stack.append(max(nout, 1))
        try:
            out = ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()
        if isinstance(out, tuple):
            return list(out)
        return [out]

    def is_text(v):
        return text_of(v) is not None

    def num_mat(name, v, what):
        a = np.asarray(v)
        if a.dtype == object or np.iscomplexobj(a) \
                or a.dtype.kind not in "fiub":
            err(name, f"{what} ماتریس حقیقی است")
        a = np.asarray(a, dtype=float)
        if a.ndim == 1:
            a = a.reshape(-1, 1)
        if a.ndim != 2:
            err(name, f"{what} ماتریس دوبعدی است")
        return a

    def scalar_num(name, v, what):
        a = np.asarray(v)
        if a.size != 1 or a.dtype.kind not in "fiub":
            err(name, f"{what} عدد اسکالر است")
        return float(a.ravel()[0])

    # D1 + D2 -----------------------------------------------
    def anova2(it, a):
        name = "anova2"
        if not 1 <= len(a) <= 3:
            err(name, "یک تا سه ورودی می‌خواهد: "
                "[p, tbl] = anova2(y, reps, displayopt)")
        reps = 1
        if len(a) >= 2:
            if is_text(a[1]):
                err(name, "reps عدد صحیح مثبت است؛ displayopt "
                    "ورودی سوم است")
            reps = scalar_num(name, a[1], "reps")
            if reps < 1 or reps != int(reps):
                err(name, "reps عدد صحیح مثبت است")
            reps = int(reps)
        if len(a) == 3:
            disp = text_of(a[2])
            if disp is None or disp.strip().lower() \
                    not in ("on", "off"):
                err(name, "displayopt یا 'on' است یا 'off'")
        outs = call_orig(name, it, a[:2] if len(a) >= 2
                         else a[:1], 3)
        if reps == 1:
            p = np.asarray(outs[0], dtype=float)
            outs[0] = p[:, :2]
        return multi_out(it, outs)

    # D3 ----------------------------------------------------
    def friedman(it, a):
        name = "friedman"
        if not 1 <= len(a) <= 3:
            err(name, "یک تا سه ورودی می‌خواهد: "
                "[p, tbl, stats] = friedman(x, reps, "
                "displayopt)")
        reps = 1
        if len(a) >= 2:
            if is_text(a[1]):
                err(name, "reps عدد صحیح مثبت است")
            reps = scalar_num(name, a[1], "reps")
            if reps < 1 or reps != int(reps):
                err(name, "reps عدد صحیح مثبت است")
            reps = int(reps)
        if len(a) == 3:
            disp = text_of(a[2])
            if disp is None or disp.strip().lower() \
                    not in ("on", "off"):
                err(name, "ورودی پایانی 'on' یا 'off' است")
        if reps == 1:
            return ORIG[name](it, a)
        X = num_mat(name, a[0], "x")
        rows, c = X.shape
        if c < 2 or rows < 2:
            err(name, "x دست‌کم دو سطر و دو ستون می‌خواهد")
        if rows % reps:
            err(name, "شمار سطرها باید مضربی از reps باشد")
        if np.isnan(X).any():
            err(name, "NaN در بلوک رتبه نمی‌گیرد")
        b = rows // reps
        ranks = np.empty_like(X)
        tie = 0.0
        for j in range(b):
            blk = X[j * reps:(j + 1) * reps]
            ranks[j * reps:(j + 1) * reps] = \
                np.asarray(rankdata(blk.ravel()),
                           dtype=float).reshape(reps, c)
            _, counts = np.unique(blk, return_counts=True)
            tie += float((counts ** 3 - counts).sum())
        grand = ranks.mean()
        col_mean = ranks.mean(0)
        cell = ranks.reshape(b, reps, c).mean(1)
        block_mean = cell.mean(1)
        ss_col = b * reps * float(((col_mean - grand) ** 2).sum())
        ss_int = reps * float(
            ((cell - block_mean[:, None] - col_mean[None, :]
              + grand) ** 2).sum())
        ss_err = float(((ranks.reshape(b, reps, c)
                         - cell[:, None, :]) ** 2).sum())
        ss_tot = float(((ranks - grand) ** 2).sum())
        sigmasq = c * reps * (reps * c + 1) / 12.0
        if tie > 0:
            sigmasq -= tie / (12.0 * b * (reps * c - 1))
        chi = ss_col / sigmasq if sigmasq > 0 else 0.0
        p = float(chi2_dist.sf(chi, c - 1))
        df_col, df_int = c - 1, (b - 1) * (c - 1)
        df_err, df_tot = b * c * (reps - 1), rows * c - 1

        def cellv(v):
            return np.array([[float(v)]])

        def ms(ss, df):
            return ss / df if df > 0 else np.nan

        tbl = CellArray([
            ["Source", "SS", "df", "MS", "Chi-sq",
             "Prob>Chi-sq"],
            ["Columns", cellv(ss_col), cellv(df_col),
             cellv(ms(ss_col, df_col)), cellv(chi), cellv(p)],
            ["Interaction", cellv(ss_int), cellv(df_int),
             cellv(ms(ss_int, df_int)), cellv(np.nan),
             cellv(np.nan)],
            ["Error", cellv(ss_err), cellv(df_err),
             cellv(ms(ss_err, df_err)), cellv(np.nan),
             cellv(np.nan)],
            ["Total", cellv(ss_tot), cellv(df_tot),
             cellv(ms(ss_tot, df_tot)), cellv(np.nan),
             cellv(np.nan)],
        ])
        stats = StructArray(
            ["meanranks", "n", "sigma"],
            [[{"meanranks": col_mean.reshape(1, c),
               "n": cellv(b),
               "sigma": cellv(np.sqrt(b * sigmasq))}]])
        return multi_out(it, [cellv(p), tbl, stats])

    # D4 ----------------------------------------------------
    def kstest2(it, a):
        name = "kstest2"
        if len(a) < 2:
            err(name, "دو نمونه می‌خواهد: "
                "[h, p, ksstat] = kstest2(x1, x2)")
        rest = list(a[2:])
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        exact = None
        keep = []
        alpha, tail = 0.05, "unequal"
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(name, "نام گزینه رشته است")
            k = key.strip().lower()
            if k == "exact":
                v = rest[i + 1]
                tv = text_of(v)
                if tv is not None:
                    tv = tv.strip().lower()
                    if tv not in ("on", "off"):
                        err(name, "Exact یا 'on' است یا 'off'")
                    exact = tv == "on"
                else:
                    exact = bool(scalar_num(name, v, "Exact"))
            else:
                keep += [rest[i], rest[i + 1]]
                if k == "alpha":
                    alpha = scalar_num(name, rest[i + 1],
                                       "Alpha")
                elif k == "tail":
                    tv = text_of(rest[i + 1])
                    if tv is not None:
                        tail = tv.strip().lower()
        if not exact:
            return ORIG[name](it, [a[0], a[1]] + keep)
        outs = call_orig(name, it, [a[0], a[1]] + keep, 3)
        x = num_mat(name, a[0], "x1").ravel()
        y = num_mat(name, a[1], "x2").ravel()
        x = x[~np.isnan(x)]
        y = y[~np.isnan(y)]
        alt = {"unequal": "two-sided", "larger": "greater",
               "smaller": "less"}.get(tail)
        if alt is None:
            err(name, "Tail یکی از 'unequal' و 'larger' و "
                "'smaller' است")
        p = float(ks_2samp(x, y, alternative=alt,
                           method="exact").pvalue)
        outs[0] = np.array([[bool(p < alpha)]])
        outs[1] = np.array([[p]])
        return multi_out(it, outs)

    # D5 ----------------------------------------------------
    DISTR = {"norm": "norm", "normal": "norm",
             "exp": "exp", "exponential": "exp",
             "ev": "ev", "extreme value": "ev"}

    def lillietest(it, a):
        name = "lillietest"
        if not a:
            err(name, "یک ورودی می‌خواهد: "
                "[h, p, kstat, critval] = lillietest(x)")
        rest = list(a[1:])
        alpha = distr = mctol = None
        if rest and not is_text(rest[0]):
            av = np.asarray(rest.pop(0))
            if av.size:
                alpha = av
            # positional distr follows alpha (or [] placeholder)
            if rest and is_text(rest[0]) and \
                    text_of(rest[0]).strip().lower() in DISTR:
                distr = text_of(rest.pop(0)).strip().lower()
                if rest and not is_text(rest[0]):
                    mctol = rest.pop(0)
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند: "
                "'Alpha', 0.01")
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(name, "نام گزینه رشته است: 'Alpha', 0.01")
            k = key.strip().lower()
            if k == "alpha":
                alpha = rest[i + 1]
            elif k in ("distribution", "distr"):
                tv = text_of(rest[i + 1])
                if tv is None or tv.strip().lower() \
                        not in DISTR:
                    err(name, "Distribution یکی از 'normal' و "
                        "'exponential' و 'extreme value' است")
                distr = tv.strip().lower()
            elif k == "mctol":
                mctol = rest[i + 1]
            else:
                err(name, f"گزینهٔ '{key}' شناخته نیست؛ "
                    "Alpha و Distribution و MCTol")
        args = [a[0]]
        if alpha is not None:
            args += ["Alpha", alpha]
        if distr is not None:
            args += ["Distribution", DISTR[distr]]
        if mctol is not None:
            args += ["MCTol", mctol]
        return ORIG[name](it, args)

    # D6 ----------------------------------------------------
    def partialcorr(it, a):
        name = "partialcorr"
        pos = []
        rest = list(a)
        while rest and not is_text(rest[0]):
            pos.append(rest.pop(0))
        if not 1 <= len(pos) <= 3:
            err(name, "یک تا سه ورودی ماتریسی می‌خواهد: "
                "rho = partialcorr(X, Z) یا "
                "[r, p] = partialcorr(x, y, Z)")
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        typ, rows_mode, tail = "pearson", "all", "both"
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            val = text_of(rest[i + 1])
            if key is None or val is None:
                err(name, "گزینه‌ها جفت نام-مقدار رشته‌ای‌اند")
            k, v = key.strip().lower(), val.strip().lower()
            if k == "type" and v in ("pearson", "spearman"):
                typ = v
            elif k == "rows" and v in ("all", "complete",
                                       "pairwise"):
                rows_mode = v
            elif k == "tail" and v in ("both", "right",
                                       "left"):
                tail = v
            else:
                err(name, f"گزینهٔ '{key}' با مقدار '{val}' "
                    "شناخته نیست؛ Type و Rows و Tail")
        mats = [num_mat(name, v, "ورودی") for v in pos]
        if len(mats) > 1:
            # core accepted row-vector x/y/Z; a 1-by-m input
            # whose length matches another input's row count
            # is that many observations of one variable
            row_counts = {m.shape[0] for m in mats
                          if m.shape[0] > 1}
            mats = [m.T if m.shape[0] == 1 and m.shape[1] > 1
                    and (m.shape[1] in row_counts
                         or not row_counts) else m
                    for m in mats]
        n = mats[0].shape[0]
        if any(m.shape[0] != n for m in mats):
            err(name, "همهٔ ورودی‌ها شمار سطر یکسان می‌خواهند")
        if len(mats) == 1:
            A, Z = mats[0], None
            pairs = [(i, j, [k for k in range(A.shape[1])
                             if k not in (i, j)])
                     for i in range(A.shape[1])
                     for j in range(A.shape[1])]
            shape = (A.shape[1], A.shape[1])
            q_nom = max(A.shape[1] - 2, 0)
        elif len(mats) == 2:
            A, Z = mats
            pairs = [(i, j, None)
                     for i in range(A.shape[1])
                     for j in range(A.shape[1])]
            shape = (A.shape[1], A.shape[1])
            q_nom = Z.shape[1]
        else:
            A = np.column_stack([mats[0], mats[1]])
            Z = mats[2]
            px = mats[0].shape[1]
            pairs = [(i, px + j, None)
                     for i in range(px)
                     for j in range(mats[1].shape[1])]
            shape = (px, mats[1].shape[1])
            q_nom = Z.shape[1]
        if rows_mode == "complete":
            allm = A if Z is None else np.column_stack([A, Z])
            keep_all = ~np.isnan(allm).any(1)
        rho = np.full(shape, np.nan)
        pval = np.full(shape, np.nan)
        for i, j, others in pairs:
            if others is not None:
                ctrl = A[:, others] if others \
                    else np.empty((n, 0))
            else:
                ctrl = Z
            cols = np.column_stack([A[:, i], A[:, j], ctrl])
            if rows_mode == "complete":
                keep = keep_all
            elif rows_mode == "pairwise":
                keep = ~np.isnan(cols).any(1)
            else:
                if np.isnan(cols).any():
                    continue
                keep = np.ones(n, bool)
            c = cols[keep]
            if typ == "spearman" and c.shape[0]:
                c = np.apply_along_axis(
                    lambda col: np.asarray(rankdata(col),
                                           dtype=float), 0, c)
            nn = c.shape[0]
            q = ctrl.shape[1]
            if nn < 3:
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
            oi = i if len(mats) < 3 else i
            oj = j if len(mats) < 3 else j - mats[0].shape[1]
            rho[oi, oj] = r
            df = nn - q - 2
            if df <= 0:
                continue
            if abs(r) >= 1.0:
                pval[oi, oj] = 0.0 if (tail == "both"
                                       or (tail == "right")
                                       == (r > 0)) else 1.0
            else:
                tstat = r * np.sqrt(df / (1 - r * r))
                if tail == "right":
                    pval[oi, oj] = float(t_dist.sf(tstat, df))
                elif tail == "left":
                    pval[oi, oj] = float(t_dist.cdf(tstat, df))
                else:
                    pval[oi, oj] = float(
                        2 * t_dist.sf(abs(tstat), df))
        if len(mats) < 3:
            np.fill_diagonal(rho, 1.0)
            np.fill_diagonal(
                pval, 1.0 if tail == "left" else 0.0)
        stats = StructArray(
            ["dof", "n", "nConditioning"],
            [[{"dof": np.array([[float(n - q_nom - 2)]]),
               "n": np.array([[float(n)]]),
               "nConditioning": np.array([[float(q_nom)]])}]])
        return multi_out(it, [rho, pval, stats])

    # D7 ----------------------------------------------------
    def make_dim2(name):
        def run(it, a):
            dim2 = False
            for i, v in enumerate(a):
                tv = text_of(v)
                if tv is not None and tv.strip().lower() \
                        == "dim" and i + 1 < len(a):
                    dv = np.asarray(a[i + 1])
                    if dv.size == 1 and dv.dtype.kind in "fiu" \
                            and float(dv.ravel()[0]) == 2.0:
                        dim2 = True
            if not dim2:
                return ORIG[name](it, a)
            outs = call_orig(name, it, a, 4)
            for idx in range(min(3, len(outs))):
                arr = np.asarray(outs[idx])
                if arr.ndim == 2:
                    outs[idx] = arr.T.copy()
            if len(outs) >= 4:
                fourth = outs[3]
                if isinstance(fourth, StructArray):
                    row = fourth.data[0][0]
                    new = {}
                    for f in fourth.fields:
                        arr = np.asarray(row[f])
                        new[f] = arr.T.copy() \
                            if arr.ndim == 2 and arr.size > 1 \
                            else row[f]
                    outs[3] = StructArray(fourth.fields, [[new]])
                else:
                    arr = np.asarray(fourth)
                    if arr.ndim == 2:
                        outs[3] = arr.T.copy()
            return multi_out(it, outs)

        return run

    # D8 ----------------------------------------------------
    def vartestn(it, a):
        name = "vartestn"
        if not a:
            err(name, "یک ورودی می‌خواهد: "
                "[p, stats] = vartestn(x)")
        rest = list(a[1:])
        group = None
        if rest and not is_text(rest[0]):
            group = rest.pop(0)
        if len(rest) % 2:
            err(name, "گزینه‌ها جفت نام-مقدارند")
        test_type = None
        for i in range(0, len(rest), 2):
            key = text_of(rest[i])
            if key is None:
                err(name, "نام گزینه رشته است")
            k = key.strip().lower()
            if k == "testtype":
                tv = text_of(rest[i + 1])
                if tv is None:
                    err(name, "TestType رشته است")
                test_type = tv.strip()
            elif k == "display":
                tv = text_of(rest[i + 1])
                if tv is None or tv.strip().lower() \
                        not in ("on", "off"):
                    err(name, "Display یا 'on' است یا 'off'")
            else:
                err(name, f"گزینهٔ '{key}' شناخته نیست؛ "
                    "TestType و Display")
        if test_type is not None \
                and test_type.lower() != "bartlett":
            return ORIG[name](it, a)
        # Bartlett (explicit or documented default)
        if group is not None and np.asarray(group).size == 0 \
                and not isinstance(group, CellArray):
            err(name, "group هم‌اندازهٔ x است")
        if group is None:
            X = num_mat(name, a[0], "x")
            if X.shape[1] < 2 or X.shape[0] < 2:
                err(name, "x ماتریس است (هر ستون یک گروه) یا "
                    "بردار با group")
            groups = [X[:, j][~np.isnan(X[:, j])]
                      for j in range(X.shape[1])]
            labels = np.arange(1, X.shape[1] + 1,
                               dtype=float).reshape(-1, 1)
        else:
            x = num_mat(name, a[0], "x").ravel()
            if isinstance(group, CellArray):
                gvals = [text_of(c) for c in
                         np.asarray(group.data,
                                    dtype=object).ravel()]
                if any(g is None for g in gvals):
                    err(name, "group بردار عددی یا سلولی است")
                uniq = sorted(set(gvals))
                gidx = np.array([uniq.index(g) for g in gvals])
                labels = np.arange(1, len(uniq) + 1,
                                   dtype=float).reshape(-1, 1)
            else:
                g = num_mat(name, group, "group").ravel()
                if g.size != x.size:
                    err(name, "group هم‌اندازهٔ x است")
                uniq = np.unique(g[~np.isnan(g)])
                gidx = np.searchsorted(uniq, g)
                labels = uniq.reshape(-1, 1).astype(float)
            if gidx.size != x.size:
                err(name, "group هم‌اندازهٔ x است")
            groups = []
            for gi in range(len(labels)):
                sel = x[(gidx == gi) & ~np.isnan(x)]
                groups.append(sel)
        if len(groups) < 2 or any(g.size < 2 for g in groups):
            err(name, "هر گروه دست‌کم دو مشاهده می‌خواهد")
        res = bartlett(*groups)
        stats = StructArray(
            ["chisqstat", "df", "groups"],
            [[{"chisqstat": np.array([[float(res.statistic)]]),
               "df": np.array([[float(len(groups) - 1)]]),
               "groups": labels}]])
        return multi_out(it, [np.array([[float(res.pvalue)]]),
                              stats])

    out = {}
    for name, fn in (("anova2", anova2),
                     ("friedman", friedman),
                     ("kstest2", kstest2),
                     ("lillietest", lillietest),
                     ("partialcorr", partialcorr),
                     ("ttest", make_dim2("ttest")),
                     ("ttest2", make_dim2("ttest2")),
                     ("ztest", make_dim2("ztest")),
                     ("vartest", make_dim2("vartest")),
                     ("vartest2", make_dim2("vartest2")),
                     ("vartestn", vartestn)):
        out[name] = (fn, HELP[name], ARITY[name],
                     CATEGORY[name])
    return out
