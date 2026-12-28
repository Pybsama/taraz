"""گام ۵۸۵ — رسیدگی به کاتالوگ D1 تا D8 بیوانفورماتیک گام ۵۸۲.

phytree شیء ساختارپایه با روش‌های تابعی مستند است؛ ماتریس‌های
نام‌دار خانه (BLOSUM50 و BLOSUM62 و PAM250 و DAYHOFF و GONNET
و NUC44)، روش‌های Hasegawa و Nei-Tamura، درخت راهنمای Gonnet
و DelayCutoff و وزن THG، میدان‌های مستند فایل و PDB و
Ramachandran، RNG خانه در hmmgenerate و کدهای ژنتیکی خانه در
dnds ساخته شد. سطح‌های دیگر ماتریس، LWL و PBL، URL برخط و
نحو نقطه‌ای روش در پین ماند و در compat585-fa.md نام برده شد.
ثبت با glob خودکار ext_compat*.py است و این ماژول پس از
ext_fuzz582.py بار می‌شود؛ mr.py دست نخورد.
"""

import datetime
import itertools
import math
import os
import re


def register(H):
    import mr as _mr

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    cat = "بیوانفورماتیک و توالی"
    ORIG = dict(_mr.BUILTINS)
    ORIG_HELP = dict(_mr.BUILTIN_HELP)
    ORIG_ARITY = dict(_mr.BUILTIN_ARITY)
    ORIG_CAT = {}
    for _t, _ns in _mr._HELP_CATEGORIES:
        for _n in _ns:
            ORIG_CAT[_n] = _t

    AA20 = "ARNDCQEGHILKMFPSTWYV"
    NT4 = "ACGT"
    PROPS = ["NumLeaves", "NumBranches", "NumNodes",
             "Pointers", "Distances", "LeafNames",
             "BranchNames", "NodeNames"]
    METHODS = ["cluster", "get", "getbyname",
               "getcanonical", "getmatrix", "getnewickstr",
               "pdist", "plot", "prune", "reorder",
               "reroot", "select", "subtree", "view",
               "weights"]

    class phytree(StructArray):
        """MATLAB phytree object (struct-backed, step 585)."""

        def copy(self):
            return phytree(self.fields, self.data)

        def transpose(self):
            r, c = self.shape
            return phytree(
                self.fields,
                [[self.data[i][j] for i in range(r)]
                 for j in range(c)])

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی‌ها نادرست است")

    def struct_of(pairs):
        if isinstance(pairs, dict):
            pairs = list(pairs.items())
        return StructArray([k for k, _ in pairs],
                           [[dict(pairs)]])

    def struct_array(fields, records):
        if not records:
            return StructArray(fields, [[]])
        return StructArray(fields, [list(records)])

    def cell_of(items):
        return CellArray([list(items)])

    def cell_col(items):
        return CellArray([[x] for x in items])

    def fields_of(v):
        if isinstance(v, StructArray) and v.shape == (1, 1):
            return v.data[0][0]
        return None

    def cell_items(v):
        if not isinstance(v, CellArray):
            return None
        if getattr(v, "_nd_flat", None) is not None:
            return list(v._nd_flat)
        r, c = v.shape
        return [v.data[i][j] for j in range(c)
                for i in range(r)]

    def text_arg(name, v, what="ورودی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is None:
            err(name, f"{what} رشته باشد")
        return str(t)

    def arr(name, v, what="ورودی"):
        if text_of(v) is not None or isinstance(
                v, (StructArray, CellArray, StringArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        try:
            a = as_array(v)
        except Exception:
            err(name, f"{what} آرایهٔ عددی باشد")
        if not isinstance(a, np.ndarray) or a.ndim < 2:
            err(name, f"{what} آرایهٔ عددی باشد")
        if np.iscomplexobj(a):
            if np.any(a.imag != 0):
                err(name, f"{what} حقیقی باشد")
            a = a.real
        return a.astype(float)

    def scalar(name, v, what):
        a = arr(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر باشد")
        return float(a.ravel()[0])

    def truthy(name, v, what):
        if isinstance(v, str) or text_of(v) is not None:
            t = text_arg(name, v, what).strip().lower()
            if t in ("true", "on", "yes"):
                return True
            if t in ("false", "off", "no"):
                return False
            err(name, f"{what} منطقی باشد")
        return scalar(name, v, what) != 0

    def opts_of(name, a, keys):
        return name_value(name, list(a), keys) if a else {}

    def row(v):
        return np.asarray(v, dtype=float).reshape(1, -1)

    def col(v):
        return np.asarray(v, dtype=float).reshape(-1, 1)

    def call_orig(name, it, args, nout=1):
        if name not in ORIG:
            err(name, "تابع اصلی در این خانه نیست")
        it._nout_stack.append(max(1, nout))
        try:
            return ORIG[name](it, list(args))
        finally:
            it._nout_stack.pop()

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    # ---------- sequence inputs ----------
    def seq_of(name, v, what="توالی"):
        t = v if isinstance(v, str) else text_of(v)
        if t is not None:
            return str(t).strip().upper().replace(" ", "")
        f = fields_of(v)
        if f is not None and "Sequence" in f:
            return seq_of(name, f["Sequence"], what)
        err(name, f"{what} رشته یا ساختار Sequence باشد")

    def seqs_of(name, v):
        """(seqs, heads, kind, shape, records)."""
        if isinstance(v, StructArray):
            seqs, heads, records = [], [], []
            for r in v.data:
                for rec in r:
                    if "Sequence" not in rec:
                        err(name, "ساختار میدان Sequence ندارد")
                    records.append(rec)
                    seqs.append(seq_of(name, rec["Sequence"]))
                    heads.append(str(rec.get(
                        "Header", rec.get("Name", ""))))
            return seqs, heads, "struct", v.shape, records
        items = cell_items(v)
        if items is not None:
            seqs, heads = [], []
            for it_ in items:
                f = fields_of(it_)
                seqs.append(seq_of(name, it_))
                heads.append(str(f.get("Header", ""))
                             if f is not None else "")
            return seqs, heads, "cell", v.shape, None
        if isinstance(v, StringArray):
            seqs = [str(x).upper() for r in v.data for x in r]
            return seqs, [""] * len(seqs), "string", \
                v.shape, None
        t = v if isinstance(v, str) else text_of(v)
        if t is not None:
            return [seq_of(name, v)], [""], "char", (1, 1), None
        err(name, "توالی‌ها سلول یا ساختار یا رشته باشند")

    def text_items(name, v, what="نام"):
        items = cell_items(v)
        if items is not None:
            return [text_arg(name, x, what) for x in items]
        if isinstance(v, StringArray):
            return [str(x) for r in v.data for x in r]
        if isinstance(v, StructArray):
            out = []
            for r in v.data:
                for rec in r:
                    out.append(str(rec.get(
                        "Header", rec.get("Name", ""))))
            return out
        return [text_arg(name, v, what)]

    def alphabet_of(name, seqs, opt=None):
        if opt is not None:
            t = text_arg(name, opt, "Alphabet").upper()
            if t not in ("AA", "NT"):
                err(name, "Alphabet یکی از AA و NT باشد")
            return t
        nt = set("ACGTUN-RYKMSWBDHV")
        for s in seqs:
            if any(ch not in nt for ch in s):
                return "AA"
        return "NT"

    # ---------- scoring matrices ----------
    def named_matrix(it, name, mat_name, alpha):
        nm = mat_name.strip().upper()
        if nm == "NUC44":
            if alpha != "NT":
                err(name, "NUC44 فقط نوکلئوتیدی است")
            mat, info = call_orig("nuc44", it, [], 2)
            return np.asarray(mat, float)[:4, :4], 1.0
        if nm in ("BLOSUM50", "BLOSUM62"):
            if alpha != "AA":
                err(name, f"{nm} فقط آمینواسیدی است")
            mat, info = call_orig(
                "blosum", it,
                [np.array([[float(nm[6:])]])], 2)
        elif nm == "PAM250":
            if alpha != "AA":
                err(name, "PAM250 فقط آمینواسیدی است")
            mat, info = call_orig(
                "pam", it, [np.array([[250.0]])], 2)
        elif nm == "DAYHOFF":
            if alpha != "AA":
                err(name, "DAYHOFF فقط آمینواسیدی است")
            mat, info = call_orig("dayhoff", it, [], 2)
        elif nm == "GONNET":
            if alpha != "AA":
                err(name, "GONNET فقط آمینواسیدی است")
            mat, info = call_orig("gonnet", it, [], 2)
        else:
            err(name, f"ماتریس نام‌دار '{mat_name}' در این "
                      "خانه نیست؛ BLOSUM50 و BLOSUM62 و "
                      "PAM250 و DAYHOFF و GONNET و NUC44 "
                      "هست و سطح‌های دیگر ماندهٔ کاتالوگ است")
        scale = float(np.asarray(
            fields_of(info)["Scale"]).ravel()[0])
        return np.asarray(mat, float)[:20, :20], scale

    def scoring_matrix(it, name, value, alpha):
        """(matrix, is_named) for named or numeric value."""
        t = value if isinstance(value, str) \
            else text_of(value)
        if t is not None:
            mat, _scale = named_matrix(it, name, t, alpha)
            return mat, True
        mat = arr(name, value, "ScoringMatrix")
        want = 4 if alpha == "NT" else 20
        if mat.shape[0] != mat.shape[1] \
                or mat.shape[0] < want:
            err(name, "ScoringMatrix با الفبا نمی‌خواند")
        return mat[:want, :want], False

    def default_matrix(it, name, alpha):
        return named_matrix(
            it, name,
            "NUC44" if alpha == "NT" else "BLOSUM50",
            alpha)[0]

    def score_fn_of(mat, alpha):
        order = NT4 if alpha == "NT" else AA20
        idx = {c: i for i, c in enumerate(order)}

        def f(a, b):
            a = "T" if a == "U" else a
            b = "T" if b == "U" else b
            if a in idx and b in idx:
                return float(mat[idx[a], idx[b]])
            return 5.0 if a == b else -4.0
        return f

    def nw_align(s1, s2, score_fn, gap_open=8.0,
                 gap_extend=None, terminal_free=False):
        if gap_extend is None:
            gap_extend = gap_open
        n, m = len(s1), len(s2)
        NEG = -1e18
        M = np.full((n + 1, m + 1), NEG)
        Ix = np.full((n + 1, m + 1), NEG)
        Iy = np.full((n + 1, m + 1), NEG)
        M[0, 0] = 0.0
        for i in range(1, n + 1):
            Ix[i, 0] = 0.0 if terminal_free else \
                -(gap_open + (i - 1) * gap_extend)
            M[i, 0] = Ix[i, 0]
        for j in range(1, m + 1):
            Iy[0, j] = 0.0 if terminal_free else \
                -(gap_open + (j - 1) * gap_extend)
            M[0, j] = Iy[0, j]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                Ix[i, j] = max(M[i - 1, j] - gap_open,
                               Ix[i - 1, j] - gap_extend)
                Iy[i, j] = max(M[i, j - 1] - gap_open,
                               Iy[i, j - 1] - gap_extend)
                M[i, j] = max(
                    M[i - 1, j - 1] + score_fn(s1[i - 1],
                                               s2[j - 1]),
                    Ix[i, j], Iy[i, j])
        if terminal_free:
            cand = [(M[n, j], n, j) for j in range(m + 1)] + \
                   [(M[i, m], i, m) for i in range(n + 1)]
            best, i, j = max(cand)
        else:
            best, i, j = M[n, m], n, m
        a1, a2, state = [], [], 0
        while i > 0 or j > 0:
            if state == 1:
                a1.append(s1[i - 1]); a2.append("-")
                state = 0 if abs(Ix[i, j] - (M[i - 1, j]
                                             - gap_open)) < 1e-9 \
                    else 1
                i -= 1
            elif state == 2:
                a1.append("-"); a2.append(s2[j - 1])
                state = 0 if abs(Iy[i, j] - (M[i, j - 1]
                                             - gap_open)) < 1e-9 \
                    else 2
                j -= 1
            elif i > 0 and j > 0 and abs(
                    M[i, j] - (M[i - 1, j - 1] + score_fn(
                        s1[i - 1], s2[j - 1]))) < 1e-9:
                a1.append(s1[i - 1]); a2.append(s2[j - 1])
                i -= 1; j -= 1
            elif i > 0 and abs(M[i, j] - Ix[i, j]) < 1e-9:
                state = 1
            elif j > 0 and abs(M[i, j] - Iy[i, j]) < 1e-9:
                state = 2
            elif i > 0:
                state = 1
            else:
                state = 2
        return float(best), "".join(reversed(a1)), \
            "".join(reversed(a2))

    # ---------- profile alignment ----------
    def profile_of(seqs, alpha, weights=None):
        order = NT4 if alpha == "NT" else AA20
        L = len(seqs[0]) if seqs else 0
        P = np.zeros((len(order) + 1, L))
        idx = {c: i for i, c in enumerate(order)}
        if weights is None:
            weights = [1.0] * len(seqs)
        for s, w in zip(seqs, weights):
            for j, c in enumerate(s):
                if c == "-":
                    P[-1, j] += w
                elif c in idx:
                    P[idx[c], j] += w
                elif alpha == "NT" and c == "U":
                    P[idx["T"], j] += w
        return P

    def gap_at(spec, index):
        a = np.asarray(spec, dtype=float).ravel()
        if a.size == 1:
            return float(a[0])
        if index < a.size:
            return float(a[index])
        return float(a[-1])

    def prof_align_core(P, Q, S, g1, g2, e1, e2,
                        existing=True, terminal=False):
        R = P.shape[0]
        n, m = P.shape[1], Q.shape[1]
        full = np.zeros((R, R))
        full[:R - 1, :R - 1] = S
        fp = P / np.maximum(P.sum(axis=0, keepdims=True),
                            1e-12)
        fq = Q / np.maximum(Q.sum(axis=0, keepdims=True),
                            1e-12)
        col_score = fp.T @ full @ fq
        gap_p = fp[-1]
        gap_q = fq[-1]

        def open_in_q(i):   # gap in Q opposite P column i
            v = gap_at(g2, i)
            return v * (1 - gap_p[i]) if existing else v

        def open_in_p(j):   # gap in P opposite Q column j
            v = gap_at(g1, j)
            return v * (1 - gap_q[j]) if existing else v
        NEG = -1e18
        M = np.full((n + 1, m + 1), NEG)
        Dd = np.full((n + 1, m + 1), NEG)
        Ix = np.full((n + 1, m + 1), NEG)
        Iy = np.full((n + 1, m + 1), NEG)
        M[0, 0] = Dd[0, 0] = 0.0
        for i in range(1, n + 1):
            Ix[i, 0] = 0.0 if terminal else max(
                max(Dd[i - 1, 0], Iy[i - 1, 0])
                - open_in_q(i - 1),
                Ix[i - 1, 0] - gap_at(e2, i - 1))
            M[i, 0] = Ix[i, 0]
        for j in range(1, m + 1):
            Iy[0, j] = 0.0 if terminal else max(
                max(Dd[0, j - 1], Ix[0, j - 1])
                - open_in_p(j - 1),
                Iy[0, j - 1] - gap_at(e1, j - 1))
            M[0, j] = Iy[0, j]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                Dd[i, j] = M[i - 1, j - 1] \
                    + col_score[i - 1, j - 1]
                Ix[i, j] = max(
                    max(Dd[i - 1, j], Iy[i - 1, j])
                    - open_in_q(i - 1),
                    Ix[i - 1, j] - gap_at(e2, i - 1))
                Iy[i, j] = max(
                    max(Dd[i, j - 1], Ix[i, j - 1])
                    - open_in_p(j - 1),
                    Iy[i, j - 1] - gap_at(e1, j - 1))
                M[i, j] = max(Dd[i, j], Ix[i, j], Iy[i, j])
        if terminal:
            cand = [(M[n, j], n, j) for j in range(m + 1)] + \
                   [(M[i, m], i, m) for i in range(n + 1)]
            best, i, j = max(cand)
            tail, ti, tj = [], i, j
            while ti < n:
                tail.append((ti + 1, 0)); ti += 1
            while tj < m:
                tail.append((0, tj + 1)); tj += 1
        else:
            best, i, j, tail = M[n, m], n, m, []
        pairs, state = [], 0
        while i > 0 or j > 0:
            if state == 3:
                pairs.append((i, j)); i -= 1; j -= 1
                state = 0
            elif state == 1:
                pairs.append((i, 0))
                if abs(Ix[i, j] - (max(Dd[i - 1, j],
                                       Iy[i - 1, j])
                                   - open_in_q(i - 1))) < 1e-9:
                    state = 3 if Dd[i - 1, j] >= Iy[i - 1, j] \
                        else 2
                    if i - 1 == 0 and j == 0:
                        state = 0
                else:
                    state = 1
                i -= 1
            elif state == 2:
                pairs.append((0, j))
                if abs(Iy[i, j] - (max(Dd[i, j - 1],
                                       Ix[i, j - 1])
                                   - open_in_p(j - 1))) < 1e-9:
                    state = 3 if Dd[i, j - 1] >= Ix[i, j - 1] \
                        else 1
                    if i == 0 and j - 1 == 0:
                        state = 0
                else:
                    state = 2
                j -= 1
            elif i > 0 and j > 0 and abs(
                    M[i, j] - Dd[i, j]) < 1e-9:
                pairs.append((i, j)); i -= 1; j -= 1
            elif i > 0 and abs(M[i, j] - Ix[i, j]) < 1e-9:
                state = 1
            elif j > 0 and abs(M[i, j] - Iy[i, j]) < 1e-9:
                state = 2
            elif i > 0:
                state = 1
            else:
                state = 2
        pairs = list(reversed(pairs)) + tail
        Prof = np.zeros((R, len(pairs)))
        H1 = np.zeros(len(pairs))
        H2 = np.zeros(len(pairs))
        for k, (i, j) in enumerate(pairs):
            H1[k], H2[k] = i, j
            if i > 0:
                Prof[:, k] += P[:, i - 1]
            else:
                Prof[-1, k] += Q[:, j - 1].sum()
            if j > 0:
                Prof[:, k] += Q[:, j - 1]
            else:
                Prof[-1, k] += P[:, i - 1].sum()
        return Prof, row(H1), row(H2), float(best)

    def parse_gap_value(it, name, value, key, sm, sx,
                        len1, len2):
        if is_handle(value):
            out = it.call_handle(
                value,
                [np.array([[sm]]), np.array([[sx]]),
                 np.array([[float(len1)]]),
                 np.array([[float(len2)]])], 1)
            return scalar(name, out, key)
        a = arr(name, value, key)
        if a.size == 1:
            return float(a.ravel()[0])
        return a.ravel()

    def gap_specs(it, name, opts, S, len1, len2,
                  legacy_default):
        sm = float(np.mean(np.diag(S)))
        off = S[~np.eye(S.shape[0], dtype=bool)]
        sx = float(np.mean(off)) if off.size else 0.0

        def pair(key, default):
            if key not in opts:
                return default, default
            v = opts[key]
            items = cell_items(v)
            if items is not None:
                if len(items) != 2:
                    err(name, f"{key} سلول دوتایی باشد")
                return (parse_gap_value(
                            it, name, items[0], key,
                            sm, sx, len1, len2),
                        parse_gap_value(
                            it, name, items[1], key,
                            sm, sx, len1, len2))
            x = parse_gap_value(it, name, v, key,
                                sm, sx, len1, len2)
            return x, x
        if legacy_default is not None:
            d_open, d_ext = legacy_default, legacy_default
        else:
            d_open, d_ext = 5.0 * sm, sm / 4.0
        g1, g2 = pair("GapOpen", d_open)
        if "ExtendGap" in opts:
            e1, e2 = pair("ExtendGap", d_ext)
        elif "GapOpen" in opts:
            e1, e2 = g1, g2
        else:
            e1, e2 = d_ext, d_ext
        return g1, g2, e1, e2

    # ---------- phytree representation ----------
    def newick_of(P, D, leaves, branches):
        n = len(leaves)
        if not P:
            return (leaves[0] if leaves else "") + ";"

        def render(node):
            if node <= n:
                return leaves[node - 1]
            b = node - n - 1
            parts = []
            for k in range(2):
                child = int(P[b][k])
                parts.append(f"{render(child)}:"
                             f"{D[b][k]:.10g}")
            nm = branches[b] if branches[b] else ""
            return "(" + ",".join(parts) + ")" + nm
        return render(n + len(P)) + ";"

    def make_tree(P, D, leaves, branches=None):
        m = len(P)
        n = len(leaves)
        if branches is None:
            branches = [""] * m
        branches = list(branches) + [""] * (m - len(branches))
        Pa = np.asarray(P, dtype=float).reshape(m, 2) \
            if m else np.zeros((0, 2))
        Da = np.asarray(D, dtype=float).reshape(m, 2) \
            if m else np.zeros((0, 2))
        fields = PROPS + ["Newick"]
        rec = {
            "NumLeaves": np.array([[float(n)]]),
            "NumBranches": np.array([[float(m)]]),
            "NumNodes": np.array([[float(n + m)]]),
            "Pointers": Pa, "Distances": Da,
            "LeafNames": cell_col(list(leaves)),
            "BranchNames": cell_col(list(branches)),
            "NodeNames": cell_col(list(leaves)
                                  + list(branches)),
            "Newick": newick_of(P, D, leaves, branches),
        }
        return phytree(fields, [[rec]])

    def tree_parts(name, v):
        f = fields_of(v)
        if f is None or "Pointers" not in f \
                or "LeafNames" not in f:
            err(name, "درخت phytree باشد")
        Pa = np.asarray(f["Pointers"], dtype=float)
        Da = np.asarray(f["Distances"], dtype=float)
        P = [[int(x) for x in r] for r in Pa] \
            if Pa.size else []
        D = [[float(x) for x in r] for r in Da] \
            if Da.size else []
        leaves = [str(x) for x in cell_items(f["LeafNames"])]
        branches = [str(x) for x in
                    cell_items(f["BranchNames"])] \
            if "BranchNames" in f else [""] * len(P)
        return P, D, leaves, branches

    def is_tree(v):
        return isinstance(v, phytree)

    def wrap_tree(v):
        if is_tree(v):
            return v
        P, D, leaves, branches = tree_parts("phytree", v)
        return make_tree(P, D, leaves, branches)

    def to_nested(P, D, leaves, branches):
        n = len(leaves)
        if not P:
            if leaves:
                return {"name": leaves[0], "leaf": True,
                        "id": 1, "children": []}
            return {"name": "", "leaf": True, "id": 0,
                    "children": []}

        def build(node):
            if node <= n:
                return {"name": leaves[node - 1],
                        "leaf": True, "id": node,
                        "children": []}
            b = node - n - 1
            return {"name": branches[b], "leaf": False,
                    "id": node,
                    "children": [(build(int(P[b][k])),
                                  float(D[b][k]))
                                 for k in range(2)]}
        return build(n + len(P))

    def from_nested(root):
        leaf_nodes = []

        def collect(node):
            if node["leaf"]:
                leaf_nodes.append(node)
            else:
                for child, _ in node["children"]:
                    collect(child)
        collect(root)
        n = len(leaf_nodes)
        leaf_id = {}
        if sorted(nd["id"] for nd in leaf_nodes) \
                == list(range(1, n + 1)):
            # preserve original leaf numbering (reroot)
            leaves = [""] * n
            for nd in leaf_nodes:
                leaves[nd["id"] - 1] = nd["name"]
                leaf_id[id(nd)] = nd["id"]
        else:
            leaves = [nd["name"] for nd in leaf_nodes]
            for k, nd in enumerate(leaf_nodes):
                leaf_id[id(nd)] = k + 1
        P, D, branches = [], [], []

        def build(node):
            if node["leaf"]:
                return leaf_id[id(node)]
            child_ids, child_ds = [], []
            for child, length in node["children"]:
                child_ids.append(build(child))
                child_ds.append(length)
            while len(child_ids) > 2:
                P.append([child_ids[0], child_ids[1]])
                D.append([child_ds[0], child_ds[1]])
                branches.append("")
                child_ids = [n + len(P)] + child_ids[2:]
                child_ds = [0.0] + child_ds[2:]
            P.append(child_ids)
            D.append(child_ds)
            branches.append(node["name"])
            return n + len(P)
        if not root["leaf"]:
            build(root)
        return P, D, leaves, branches

    def adjacency(P, D, n):
        adj = {i: [] for i in range(1, n + len(P) + 1)}
        for b, (c1, c2) in enumerate(P):
            node = n + b + 1
            for child, length in ((c1, D[b][0]),
                                  (c2, D[b][1])):
                adj[node].append((child, float(length)))
                adj[child].append((node, float(length)))
        return adj

    def patristic(P, D, n):
        adj = adjacency(P, D, n)
        out = np.zeros((n, n))
        for src in range(1, n + 1):
            dist = {src: 0.0}
            stack = [src]
            while stack:
                u = stack.pop()
                for v, w in adj[u]:
                    if v not in dist:
                        dist[v] = dist[u] + w
                        stack.append(v)
            for dst in range(1, n + 1):
                out[src - 1, dst - 1] = dist.get(dst, np.nan)
        return out

    def descendant_leaves(P, n, node):
        if node <= n:
            return {node}
        out = set()
        for child in P[node - n - 1]:
            out |= descendant_leaves(P, n, int(child))
        return out

    def selection_nodes(name, P, leaves, branches, sel):
        n = len(leaves)
        nodes = n + len(P)
        names = list(leaves) + list(branches)
        items = cell_items(sel)
        if items is not None or isinstance(sel, StringArray) \
                or text_of(sel) is not None \
                or isinstance(sel, str):
            wanted = text_items(name, sel, "نام گره")
            out = set()
            for w in wanted:
                hits = [i + 1 for i, nm in enumerate(names)
                        if nm.lower() == w.lower()]
                if not hits:
                    err(name, f"گره '{w}' در درخت نیست")
                out.update(hits)
            return out
        a = arr(name, sel, "گزینش")
        vals = a.ravel()
        raw = as_array(sel)
        if (isinstance(raw, np.ndarray)
                and raw.dtype == bool) or (
                vals.size == nodes
                and set(np.unique(vals)) <= {0.0, 1.0}
                and 0.0 in vals):
            return {i + 1 for i, v in enumerate(vals) if v}
        out = set()
        for v in vals:
            if v != int(v) or not 1 <= int(v) <= nodes:
                err(name, "شمارهٔ گره بیرون از درخت است")
            out.add(int(v))
        return out

    def filter_nested(node, keep_ids):
        """(node or None, extra length to parent)."""
        if node["leaf"]:
            return (node, 0.0) if node["id"] in keep_ids \
                else (None, 0.0)
        kept = []
        for child, length in node["children"]:
            sub, extra = filter_nested(child, keep_ids)
            if sub is not None:
                kept.append((sub, length + extra))
        if not kept:
            return None, 0.0
        if len(kept) == 1:
            return kept[0][0], kept[0][1]
        node = dict(node)
        node["children"] = kept
        return node, 0.0

    def tree_from_keep(name, P, D, leaves, branches, keep):
        if not keep:
            err(name, "هیچ برگی برگزیده نشد")
        root = to_nested(P, D, leaves, branches)
        sub, _ = filter_nested(root, keep)
        if sub is None:
            err(name, "هیچ برگی برگزیده نشد")
        return make_tree(*from_nested(sub))

    def rooted_from_adj(adj, n, leaves, branches,
                        root_neighbors):
        def build(node, parent):
            if node <= n:
                return {"name": leaves[node - 1],
                        "leaf": True, "id": node,
                        "children": []}, 0.0
            children = []
            for nb, w in adj[node]:
                if nb == parent:
                    continue
                sub, extra = build(nb, node)
                children.append((sub, w + extra))
            if len(children) == 1:
                return children[0][0], children[0][1]
            return {"name": branches[node - n - 1]
                    if node - n - 1 < len(branches) else "",
                    "leaf": False, "id": node,
                    "children": children}, 0.0
        children = []
        for nb, w in root_neighbors:
            sub, extra = build(nb, 0)
            children.append((sub, w + extra))
        if len(children) == 1:
            root = children[0][0]
        else:
            root = {"name": "", "leaf": False, "id": 0,
                    "children": children}
        return make_tree(*from_nested(root))

    def reroot_tree(name, P, D, leaves, branches, target=None):
        n = len(leaves)
        if n < 2:
            return make_tree(P, D, leaves, branches)
        adj = adjacency(P, D, n)
        names = list(leaves) + list(branches)
        if target is None or (isinstance(target, str)
                              and target.lower()
                              == "midpoint"):
            pat = patristic(P, D, n)
            i, j = np.unravel_index(np.argmax(pat), pat.shape)
            src, dst = int(i) + 1, int(j) + 1
            # path src -> dst
            parent = {src: (None, 0.0)}
            stack = [src]
            while stack:
                u = stack.pop()
                if u == dst:
                    break
                for v, w in adj[u]:
                    if v not in parent:
                        parent[v] = (u, w)
                        stack.append(v)
            path = []
            u = dst
            while u is not None:
                path.append(u)
                u = parent[u][0]
            path.reverse()
            total = pat[i, j]
            half = total / 2.0
            acc = 0.0
            for k in range(len(path) - 1):
                u, v = path[k], path[k + 1]
                w = parent[v][1]
                if acc + w >= half:
                    a_len = half - acc
                    b_len = w - a_len
                    adj2 = {x: [(y, ww) for y, ww in adj[x]
                                if {x, y} != {u, v}]
                            for x in adj}
                    return rooted_from_adj(
                        adj2, n, leaves, branches,
                        [(u, a_len), (v, b_len)])
                acc += w
            return make_tree(P, D, leaves, branches)
        # outgroup / node target: split edge to parent
        if isinstance(target, str) or text_of(target) \
                is not None:
            t = text_arg(name, target, "برون‌گروه")
            hits = [i + 1 for i, nm in enumerate(names)
                    if nm.lower() == t.lower()]
            if not hits:
                err(name, f"گره '{t}' در درخت نیست")
            node = hits[0]
        else:
            node = int(scalar(name, target, "گره"))
            if not 1 <= node <= n + len(P):
                err(name, "شمارهٔ گره بیرون از درخت است")
        if node == n + len(P):
            return make_tree(P, D, leaves, branches)
        parent_node, w = None, 0.0
        # parent in rooted representation
        for b, (c1, c2) in enumerate(P):
            if node in (c1, c2):
                parent_node = n + b + 1
                w = D[b][0] if c1 == node else D[b][1]
        if parent_node is None:
            return make_tree(P, D, leaves, branches)
        adj2 = {x: [(y, ww) for y, ww in adj[x]
                    if {x, y} != {node, parent_node}]
                for x in adj}
        return rooted_from_adj(
            adj2, n, leaves, branches,
            [(node, w / 2.0), (parent_node, w / 2.0)])

    def thg_weights(P, D, n):
        w = np.zeros(n)
        if n == 0:
            return w
        for b in range(len(P)):
            node = n + b + 1
            for k in range(2):
                child = int(P[b][k])
                desc = descendant_leaves(P, n, child)
                share = D[b][k] / max(1, len(desc))
                for leaf in desc:
                    w[leaf - 1] += share
        if w.sum() <= 0:
            return np.ones(n)
        return w * (n / w.sum())

    # ---------- D1: phytree constructor and methods ----------
    def b_phytree(it, a):
        name = "phytree"
        need(name, a, 0, 3)
        if not a:
            return make_tree([], [], [], [])
        B = arr(name, a[0], "Pointers")
        if B.ndim != 2 or B.shape[1] not in (2, 3):
            err(name, "Pointers ماتریس Mx2 باشد")
        m = B.shape[0]
        n = m + 1
        P = [[int(x) for x in r] for r in B[:, :2]]
        if np.any(B[:, :2] != np.round(B[:, :2])):
            err(name, "Pointers صحیح باشد")
        seen = [c for r in P for c in r]
        if sorted(seen) != list(range(1, n + m)):
            err(name, "Pointers درخت دودویی معتبر نیست")
        for b, (c1, c2) in enumerate(P):
            if max(c1, c2) >= n + b + 1:
                err(name, "شاخه‌ها به ترتیب زمانی باشند")
        rest = list(a[1:])
        D = None
        names = None
        if B.shape[1] == 3:
            coords = B[:, 2]
            D = [[float(coords[b] - (coords[c - n - 1]
                                     if c > n else 0.0))
                  for c in P[b]] for b in range(m)]
        while rest:
            v = rest.pop(0)
            if cell_items(v) is not None or isinstance(
                    v, (StringArray, StructArray)) \
                    or text_of(v) is not None \
                    or isinstance(v, str):
                names = text_items(name, v, "نام")
            else:
                dv = arr(name, v, "Distances")
                if dv.shape == (m, 2):
                    D = [[float(x) for x in r] for r in dv]
                elif dv.size == n + m:
                    flat = dv.ravel()
                    D = [[float(flat[c - 1]) for c in P[b]]
                         for b in range(m)]
                elif dv.size == m:
                    coords = dv.ravel()
                    D = [[float(coords[b] - (
                        coords[c - n - 1] if c > n else 0.0))
                        for c in P[b]] for b in range(m)]
                elif dv.size == 1:
                    D = [[float(dv.ravel()[0])] * 2
                         for _ in range(m)]
                else:
                    err(name, "Distances اندازهٔ درست ندارد")
        if D is None:
            D = [[1.0, 1.0] for _ in range(m)]
        leaves = [f"Leaf{i + 1}" for i in range(n)]
        branches = [f"Branch{i + 1}" for i in range(m)]
        if names is not None:
            if len(names) == n:
                leaves = names
            elif len(names) == n + m:
                leaves, branches = names[:n], names[n:]
            else:
                err(name, "شمار نام‌ها برگ‌ها یا همهٔ "
                          "گره‌ها باشد")
        return make_tree(P, D, leaves, branches)

    def b_seqlinkage(it, a):
        return wrap_tree(call_orig("seqlinkage", it, a, 1))

    def b_seqneighjoin(it, a):
        name = "seqneighjoin"
        reroot = True
        args = list(a)
        for i in range(len(args) - 1):
            t = text_of(args[i])
            if t is not None and t.lower() == "reroot":
                reroot = truthy(name, args[i + 1], "Reroot")
        tree = wrap_tree(call_orig("seqneighjoin", it, a, 1))
        if reroot:
            P, D, leaves, branches = tree_parts(name, tree)
            return reroot_tree(name, P, D, leaves, branches)
        return tree

    def strip_file_url(name, path):
        if path.startswith("file://"):
            return path[7:]
        if "://" in path:
            err(name, "URL برخط پشتیبانی نمی‌شود؛ فایل محلی "
                      "یا file:// بدهید")
        return path

    def b_phytreeread(it, a):
        name = "phytreeread"
        need(name, a, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        tree, boot = call_orig(
            "phytreeread", it, [path] + list(a[1:]), 2)
        return multi_out(it, [wrap_tree(tree), boot])

    def b_phytreewrite(it, a):
        return call_orig("phytreewrite", it, a,
                         it._nout_stack[-1])

    def prop_values(P, D, leaves, branches):
        n, m = len(leaves), len(P)
        edge = np.zeros(n + m)
        for b in range(m):
            for k in range(2):
                edge[P[b][k] - 1] = D[b][k]
        return {
            "NumLeaves": np.array([[float(n)]]),
            "NumBranches": np.array([[float(m)]]),
            "NumNodes": np.array([[float(n + m)]]),
            "Pointers": np.asarray(P, float).reshape(m, 2)
            if m else np.zeros((0, 2)),
            "Distances": col(edge),
            "LeafNames": cell_col(leaves),
            "BranchNames": cell_col(branches),
            "NodeNames": cell_col(leaves + branches),
        }

    def b_get(it, a):
        if a and is_tree(a[0]):
            P, D, leaves, branches = tree_parts("get", a[0])
            vals = prop_values(P, D, leaves, branches)
            if len(a) == 1:
                return struct_of(list(vals.items()))
            items = cell_items(a[1])
            if items is not None:
                out = []
                for x in items:
                    key = text_arg("get", x, "ویژگی")
                    if key not in vals:
                        err("get", f"ویژگی {key} در phytree نیست")
                    out.append(vals[key])
                return cell_of(out)
            key = text_arg("get", a[1], "ویژگی")
            if key not in vals:
                err("get", f"ویژگی {key} در phytree نیست")
            return vals[key]
        return call_orig("get", it, a, it._nout_stack[-1])

    def b_getbyname(it, a):
        name = "getbyname"
        need(name, a, 2)
        P, D, leaves, branches = tree_parts(name, a[0])
        opts = opts_of(name, a[2:], ["Exact"])
        exact = truthy(name, opts["Exact"], "Exact") \
            if "Exact" in opts else False
        queries = text_items(name, a[1], "Expression")
        names = leaves + branches
        cols = []
        for q in queries:
            if exact:
                cols.append([nm.lower() == q.lower()
                             for nm in names])
            else:
                try:
                    rx = re.compile(q, re.I)
                except re.error:
                    err(name, "عبارت منظم نادرست است")
                cols.append([bool(rx.search(nm))
                             for nm in names])
        return np.array(cols, dtype=bool).T \
            if cols else np.zeros((len(names), 0), bool)

    def b_prune(it, a):
        name = "prune"
        need(name, a, 2, 2)
        P, D, leaves, branches = tree_parts(name, a[0])
        n = len(leaves)
        nodes = selection_nodes(name, P, leaves, branches,
                                a[1])
        remove = set()
        for node in nodes:
            remove |= descendant_leaves(P, n, node)
        keep = set(range(1, n + 1)) - remove
        return tree_from_keep(name, P, D, leaves, branches,
                              keep)

    def b_select(it, a):
        if a and is_tree(a[0]):
            name = "select"
            need(name, a, 2, 2)
            P, D, leaves, branches = tree_parts(name, a[0])
            n = len(leaves)
            nodes = selection_nodes(name, P, leaves,
                                    branches, a[1])
            keep = set()
            for node in nodes:
                keep |= descendant_leaves(P, n, node)
            return tree_from_keep(name, P, D, leaves,
                                  branches, keep)
        return call_orig("select", it, a,
                         it._nout_stack[-1])

    def b_subtree(it, a):
        if a and is_tree(a[0]):
            name = "subtree"
            need(name, a, 2, 2)
            P, D, leaves, branches = tree_parts(name, a[0])
            n = len(leaves)
            nodes = selection_nodes(name, P, leaves,
                                    branches, a[1])
            if len(nodes) != 1:
                err(name, "subtree یک گره می‌خواهد")
            node = next(iter(nodes))
            root = to_nested(P, D, leaves, branches)

            def find(nd):
                if nd["id"] == node:
                    return nd
                for child, _ in nd["children"]:
                    hit = find(child)
                    if hit is not None:
                        return hit
                return None
            sub = find(root)
            if sub is None:
                err(name, "گره در درخت نیست")
            return make_tree(*from_nested(sub))
        return call_orig("subtree", it, a,
                         it._nout_stack[-1])

    def b_reroot(it, a):
        name = "reroot"
        need(name, a, 1, 2)
        P, D, leaves, branches = tree_parts(name, a[0])
        target = a[1] if len(a) > 1 else None
        if target is not None and text_of(target) is not None:
            target = text_of(target)
        return reroot_tree(name, P, D, leaves, branches,
                           target)

    def b_reorder(it, a):
        name = "reorder"
        need(name, a, 2, 2)
        P, D, leaves, branches = tree_parts(name, a[0])
        n = len(leaves)
        if cell_items(a[1]) is not None or isinstance(
                a[1], StringArray):
            wanted = text_items(name, a[1], "ترتیب برگ")
            perm = []
            for w in wanted:
                if w not in leaves:
                    err(name, f"برگ '{w}' در درخت نیست")
                perm.append(leaves.index(w) + 1)
        else:
            perm = [int(x) for x in
                    arr(name, a[1], "ترتیب برگ").ravel()]
        if sorted(perm) != list(range(1, n + 1)):
            err(name, "ترتیب برگ جایگشت 1 تا NumLeaves باشد")
        new_id = {old: k + 1 for k, old in enumerate(perm)}
        P2 = [[new_id[c] if c <= n else c for c in r]
              for r in P]
        leaves2 = [leaves[p - 1] for p in perm]
        return make_tree(P2, D, leaves2, branches)

    def b_getcanonical(it, a):
        name = "getcanonical"
        need(name, a, 1, 1)
        P, D, leaves, branches = tree_parts(name, a[0])
        n = len(leaves)
        root = to_nested(P, D, leaves, branches)
        leaf_order = sorted(leaves)
        leaf_id = {nm: i + 1 for i, nm in
                   enumerate(leaf_order)}
        internals = []

        def collect(node):
            if node["leaf"]:
                return {node["name"]}
            s = set()
            for child, _ in node["children"]:
                s |= collect(child)
            internals.append((len(s), min(s), node, s))
            return s
        if not root["leaf"]:
            collect(root)
        internals.sort(key=lambda x: (x[0], x[1]))
        branch_id = {id(node): n + i + 1
                     for i, (_, _, node, _) in
                     enumerate(internals)}
        Pc, Dc = [], []
        for _, _, node, _ in internals:
            children = []
            for child, length in node["children"]:
                if child["leaf"]:
                    cid = leaf_id[child["name"]]
                    first = child["name"]
                else:
                    cid = branch_id[id(child)]
                    first = min(
                        x["name"] for x in
                        [child] if x["leaf"]) \
                        if child["leaf"] else None
                    # first leaf name in subtree
                    stack, names_ = [child], []
                    while stack:
                        nd = stack.pop()
                        if nd["leaf"]:
                            names_.append(nd["name"])
                        else:
                            stack.extend(
                                c for c, _ in nd["children"])
                    first = min(names_)
                children.append((first, cid, length))
            children.sort()
            Pc.append([c[1] for c in children])
            Dc.append([c[2] for c in children])
        return multi_out(it, [
            np.asarray(Pc, float).reshape(len(Pc), 2)
            if Pc else np.zeros((0, 2)),
            np.asarray(Dc, float).reshape(len(Dc), 2)
            if Dc else np.zeros((0, 2)),
            cell_col(leaf_order)])

    def b_getnewickstr(it, a):
        name = "getnewickstr"
        need(name, a, 1)
        P, D, leaves, branches = tree_parts(name, a[0])
        opts = opts_of(name, a[1:], ["Distances",
                                    "BranchNames"])
        use_d = D
        use_b = branches
        if "Distances" in opts and not truthy(
                name, opts["Distances"], "Distances"):
            n = len(leaves)

            def render(node):
                if node <= n:
                    return leaves[node - 1]
                b = node - n - 1
                return "(" + ",".join(
                    render(int(P[b][k])) for k in range(2)) \
                    + ")"
            return render(n + len(P)) + ";" if P \
                else (leaves[0] if leaves else "") + ";"
        if "BranchNames" in opts and not truthy(
                name, opts["BranchNames"], "BranchNames"):
            use_b = [""] * len(branches)
        return newick_of(P, use_d, leaves, use_b)

    def b_getmatrix(it, a):
        name = "getmatrix"
        need(name, a, 1, 1)
        P, D, leaves, branches = tree_parts(name, a[0])
        n = len(leaves)
        M = np.zeros((n + len(P), n + len(P)))
        for b in range(len(P)):
            for k in range(2):
                M[n + b, P[b][k] - 1] = D[b][k]
        return M

    def b_weights(it, a):
        name = "weights"
        need(name, a, 1, 1)
        P, D, leaves, branches = tree_parts(name, a[0])
        return col(thg_weights(P, D, len(leaves)))

    def b_pdist(it, a):
        if a and is_tree(a[0]):
            P, D, leaves, branches = tree_parts("pdist", a[0])
            n = len(leaves)
            pat = patristic(P, D, n)
            return row([pat[i, j] for i in range(n)
                        for j in range(i + 1, n)])
        return call_orig("pdist", it, a,
                         it._nout_stack[-1])

    def b_cluster(it, a):
        if a and is_tree(a[0]):
            name = "cluster"
            need(name, a, 2, 2)
            P, D, leaves, branches = tree_parts(name, a[0])
            n = len(leaves)
            clades = [descendant_leaves(P, n, node)
                      for node in range(1, n + len(P) + 1)]
            items = cell_items(a[1])
            if items is None:
                items = [a[1]]
            out = []
            for item in items:
                if cell_items(item) is not None or \
                        isinstance(item, StringArray):
                    wanted = text_items(name, item, "خوشه")
                    s = set()
                    for w in wanted:
                        if w not in leaves:
                            err(name, f"برگ '{w}' نیست")
                        s.add(leaves.index(w) + 1)
                else:
                    s = {int(x) for x in
                         arr(name, item, "خوشه").ravel()}
                out.append(any(s == c for c in clades))
            return np.array(out, dtype=bool).reshape(-1, 1)
        return call_orig("cluster", it, a,
                         it._nout_stack[-1])

    def b_view(it, a):
        name = "view"
        need(name, a, 1, 2)
        if not is_tree(a[0]):
            err(name, "view درخت phytree می‌خواهد")
        return a[0]

    def b_phytreeviewer(it, a):
        name = "phytreeviewer"
        need(name, a, 0, 1)
        if not a:
            return make_tree([], [], [], [])
        if is_tree(a[0]):
            return a[0]
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        tree, _boot = call_orig("phytreeread", it,
                                [path], 2)
        return wrap_tree(tree)

    # object protocol (narrow, delegating otherwise)
    def b_class(it, a):
        if a and is_tree(a[0]):
            return "phytree"
        return call_orig("class", it, a, it._nout_stack[-1])

    def b_isa(it, a):
        if len(a) == 2 and is_tree(a[0]):
            want = text_arg("isa", a[1], "کلاس")
            return np.array([[want == "phytree"]])
        return call_orig("isa", it, a, it._nout_stack[-1])

    def b_isobject(it, a):
        if a and is_tree(a[0]):
            return np.array([[True]])
        return call_orig("isobject", it, a,
                         it._nout_stack[-1])

    def b_fieldnames(it, a):
        if a and is_tree(a[0]):
            return cell_col(PROPS)
        return call_orig("fieldnames", it, a,
                         it._nout_stack[-1])

    def b_properties(it, a):
        if a and is_tree(a[0]):
            return cell_col(PROPS)
        return call_orig("properties", it, a,
                         it._nout_stack[-1])

    def b_methods(it, a):
        if a and is_tree(a[0]):
            return cell_col(METHODS)
        return call_orig("methods", it, a,
                         it._nout_stack[-1])

    def b_disp(it, a):
        if a and is_tree(a[0]):
            P, D, leaves, branches = tree_parts("disp", a[0])
            print(f"  Phylogenetic tree object with "
                  f"{len(leaves)} leaves "
                  f"({len(P)} branches)")
            return np.zeros((0, 0))
        return call_orig("disp", it, a, it._nout_stack[-1])

    def b_length(it, a):
        if a and is_tree(a[0]):
            return np.array([[1.0]])
        return call_orig("length", it, a,
                         it._nout_stack[-1])

    def b_isempty(it, a):
        if a and is_tree(a[0]):
            P, D, leaves, branches = tree_parts(
                "isempty", a[0])
            return np.array([[len(leaves) == 0]])
        return call_orig("isempty", it, a,
                         it._nout_stack[-1])

    def b_size(it, a):
        if a and is_tree(a[0]):
            if len(a) == 2:
                return np.array([[1.0]])
            return row([1, 1])
        return call_orig("size", it, a, it._nout_stack[-1])

    _prev_assign = getattr(
        _mr, "_HANDLE_STRUCT_ASSIGN_HOOK", None)

    def assign_hook(value, field, val):
        if isinstance(value, phytree):
            err("phytree",
                "ویژگی‌های phytree فقط‌خواندنی‌اند")
        if _prev_assign is not None:
            return _prev_assign(value, field, val)
        return None
    _mr._HANDLE_STRUCT_ASSIGN_HOOK = assign_hook

    # ---------- D2/D3: seqpdist ----------
    def b_seqpdist(it, a):
        name = "seqpdist"
        need(name, a, 1)
        seqs, heads, kind, shape, records = seqs_of(name,
                                                    a[0])
        if len(seqs) < 2:
            err(name, "دست‌کم دو توالی لازم است")
        opts = opts_of(name, a[1:], [
            "Method", "Indels", "OptArgs",
            "PairwiseAlignment", "UseParallel",
            "Squareform", "Alphabet", "ScoringMatrix",
            "Scale", "GapOpen", "ExtendGap"])
        method_v = opts.get("Method", "Jukes-Cantor")
        handle = method_v if is_handle(method_v) else None
        method = None
        if handle is None:
            method = text_arg(name, method_v, "Method") \
                .strip().lower()
            method = {"p": "p-distance",
                      "jc": "jukes-cantor"}.get(method,
                                                 method)
        indels = text_arg(name, opts.get("Indels", "score"),
                          "Indels").strip().lower()
        indels = {"pairwise-delete": "pairwise-del",
                  "pair": "pairwise-del",
                  "complete-delete": "complete-del"}.get(
                      indels, indels)
        if indels not in ("score", "pairwise-del",
                          "complete-del"):
            err(name, "Indels یکی از score و pairwise-del "
                      "و complete-del باشد")
        # alphabet: explicit, else named matrix, else infer
        alpha = None
        if "Alphabet" in opts:
            alpha = alphabet_of(name, seqs, opts["Alphabet"])
        elif "ScoringMatrix" in opts and text_of(
                opts["ScoringMatrix"]) is not None:
            nm = text_of(opts["ScoringMatrix"]).upper()
            alpha = "NT" if nm == "NUC44" else "AA"
        else:
            alpha = alphabet_of(name, seqs)
        named = False
        mat = None
        if "ScoringMatrix" in opts:
            mat, named = scoring_matrix(
                it, name, opts["ScoringMatrix"], alpha)
        if method not in ("hasegawa", "nei-tamura") \
                and handle is None:
            # delegate, with named/default matrix numeric
            new_opts = dict(opts)
            new_opts["Indels"] = indels
            if named:
                new_opts["ScoringMatrix"] = mat
                new_opts["Alphabet"] = alpha
            elif method == "alignment-score" \
                    and "ScoringMatrix" not in opts:
                new_opts["ScoringMatrix"] = default_matrix(
                    it, name, alpha)
                new_opts["Alphabet"] = alpha
            args = [a[0]]
            for k, v in new_opts.items():
                args += [k, v]
            return call_orig("seqpdist", it, args,
                             it._nout_stack[-1])
        # own path: Hasegawa / Nei-Tamura / handle
        if mat is None:
            mat = default_matrix(it, name, alpha)
        score_fn = score_fn_of(mat, alpha)
        gap_open = scalar(name, opts["GapOpen"], "GapOpen") \
            if "GapOpen" in opts else 8.0
        gap_ext = scalar(name, opts["ExtendGap"],
                         "ExtendGap") \
            if "ExtendGap" in opts else gap_open
        scale = scalar(name, opts["Scale"], "Scale") \
            if "Scale" in opts else 1.0
        equal_len = len({len(s) for s in seqs}) == 1
        pair_align = truthy(
            name, opts["PairwiseAlignment"],
            "PairwiseAlignment") \
            if "PairwiseAlignment" in opts else not equal_len
        work = list(seqs)
        if indels == "complete-del":
            if not equal_len:
                err(name, "complete-del هم‌ترازی هم‌طول "
                          "می‌خواهد")
            keep = [j for j in range(len(work[0]))
                    if all(s[j] != "-" for s in work)]
            work = ["".join(s[j] for j in keep)
                    for s in work]
        # background frequencies
        freq = None
        if "OptArgs" in opts and handle is None:
            oa = arr(name, opts["OptArgs"], "OptArgs").ravel()
            if oa.size == 4:
                if np.any(oa < 0) or oa.sum() <= 0:
                    err(name, "OptArgs فرکانس نامنفی باشد")
                freq = list(oa / oa.sum())
        if freq is None:
            counts = [sum(s.count(c) for s in seqs)
                      for c in NT4]
            tot = sum(counts) or 1
            freq = [c / tot for c in counts]

        def dist_pair(s1, s2):
            if pair_align:
                _, s1, s2 = nw_align(
                    s1.replace("-", ""), s2.replace("-", ""),
                    score_fn, gap_open, gap_ext)
            elif len(s1) != len(s2):
                err(name, "توالی‌های ناهم‌طول "
                          "PairwiseAlignment می‌خواهند")
            if handle is not None:
                opt = opts.get("OptArgs", np.zeros((0, 0)))
                params = getattr(handle, "params", None)
                if params is not None and len(params) == 2:
                    out = it.call_handle(handle, [s1, s2], 1)
                else:
                    out = it.call_handle(
                        handle, [s1, s2, opt], 1)
                return scalar(name, out, "distfun")
            if alpha != "NT":
                err(name, f"روش {method} فقط نوکلئوتیدی است")
            pairs = [(x.replace("U", "T"),
                      y.replace("U", "T"))
                     for x, y in zip(s1, s2)
                     if x in "ACGTU" and y in "ACGTU"]
            if not pairs:
                return float("nan")
            L = len(pairs)
            P1 = sum(1 for x, y in pairs
                     if {x, y} == {"A", "G"}) / L
            P2 = sum(1 for x, y in pairs
                     if {x, y} == {"C", "T"}) / L
            Q = sum(1 for x, y in pairs
                    if x != y and {x, y} not in
                    ({"A", "G"}, {"C", "T"})) / L
            gA, gC, gG, gT = freq
            gR, gY = gA + gG, gC + gT
            if min(gR, gY) <= 0:
                return float("nan")
            A1 = gA * gG / gR
            A2 = gC * gT / gY
            C = gR * gY

            def lg(x):
                return math.log(x) if x > 0 else None
            if method == "nei-tamura":
                terms = []
                if A1 > 0:
                    v = lg(1 - P1 / (2 * A1) - Q / (2 * gR))
                    if v is None:
                        return float("nan")
                    terms.append(-2 * A1 * v)
                if A2 > 0:
                    v = lg(1 - P2 / (2 * A2) - Q / (2 * gY))
                    if v is None:
                        return float("nan")
                    terms.append(-2 * A2 * v)
                v = lg(1 - Q / (2 * C))
                if v is None:
                    return float("nan")
                terms.append(
                    -2 * (C - A1 * gY - A2 * gR) * v)
                return sum(terms)
            # Hasegawa (HKY85 pooled transitions)
            P = P1 + P2
            if A1 + A2 <= 0:
                return float("nan")
            v1 = lg(1 - P / (2 * (A1 + A2)) - Q / (2 * C))
            v2 = lg(1 - Q / (2 * C))
            if v1 is None or v2 is None:
                return float("nan")
            return (-2 * (A1 + A2) * v1
                    - 2 * (C - A1 * gY - A2 * gR) * v2)
        m = len(seqs)
        D = np.zeros((m, m))
        for j in range(m):
            for i in range(j + 1, m):
                D[i, j] = D[j, i] = \
                    dist_pair(work[i], work[j]) * scale
        if "Squareform" in opts and truthy(
                name, opts["Squareform"], "Squareform"):
            return D
        return row([D[i, j] for j in range(m)
                    for i in range(j + 1, m)])

    # ---------- D2/D5: profalign / multialign ----------
    def b_profalign(it, a):
        name = "profalign"
        need(name, a, 2)
        P = arr(name, a[0], "Prof1")
        Q = arr(name, a[1], "Prof2")
        opts = opts_of(name, a[2:], [
            "ScoringMatrix", "GapOpen", "ExtendGap",
            "ExistingGapAdjust", "TerminalGapAdjust",
            "ShowScore", "Alphabet"])
        if P.shape[0] not in (4, 5, 20, 21) or \
                Q.shape[0] not in (4, 5, 20, 21):
            err(name, "پروفایل 4 یا 5 یا 20 یا 21 سطر "
                      "داشته باشد")
        alpha = "NT" if max(P.shape[0], Q.shape[0]) <= 5 \
            else "AA"
        if "Alphabet" in opts:
            alpha = alphabet_of(name, [], opts["Alphabet"])
        R = 5 if alpha == "NT" else 21

        def pad(X):
            if X.shape[0] == R:
                return X
            return np.vstack([X, np.zeros((1, X.shape[1]))])
        P, Q = pad(P), pad(Q)
        named = False
        if "ScoringMatrix" in opts:
            if cell_items(opts["ScoringMatrix"]) is not None:
                err(name, "ScoringMatrix سلولی در profalign "
                          "پشتیبانی نمی‌شود")
            S, named = scoring_matrix(
                it, name, opts["ScoringMatrix"], alpha)
            legacy = 10.0 if named else None
        else:
            S = np.full((R - 1, R - 1), -4.0)
            np.fill_diagonal(S, 5.0)
            legacy = 8.0
        g1, g2, e1, e2 = gap_specs(
            it, name, opts, S, P.shape[1], Q.shape[1],
            legacy)
        existing = truthy(name, opts["ExistingGapAdjust"],
                          "ExistingGapAdjust") \
            if "ExistingGapAdjust" in opts else True
        terminal = truthy(name, opts["TerminalGapAdjust"],
                          "TerminalGapAdjust") \
            if "TerminalGapAdjust" in opts else False
        Prof, H1, H2, _score = prof_align_core(
            P, Q, S, g1, g2, e1, e2, existing, terminal)
        return multi_out(it, [Prof, H1, H2])

    def b_multialign(it, a):
        name = "multialign"
        need(name, a, 1)
        seqs, heads, kind, shape, records = seqs_of(name,
                                                    a[0])
        if len(seqs) < 2:
            err(name, "دست‌کم دو توالی لازم است")
        rest = list(a[1:])
        tree = None
        if rest and is_tree(rest[0]):
            tree = rest.pop(0)
        elif rest and isinstance(rest[0], StructArray) \
                and fields_of(rest[0]) is not None \
                and "Pointers" in fields_of(rest[0]):
            tree = wrap_tree(rest.pop(0))
        opts = opts_of(name, rest, [
            "ScoringMatrix", "GapOpen", "ExtendGap",
            "ExistingGapAdjust", "TerminalGapAdjust",
            "DelayCutoff", "Alphabet", "UseParallel",
            "Weights", "SMInterp", "ShowScore"])
        alpha = alphabet_of(name, seqs, opts.get("Alphabet"))
        R = 5 if alpha == "NT" else 21
        series = None
        named = False
        if "ScoringMatrix" in opts:
            v = opts["ScoringMatrix"]
            items = cell_items(v)
            if items is not None:
                series = [scoring_matrix(it, name, x,
                                         alpha)[0]
                          for x in items]
                if not series:
                    err(name, "ScoringMatrix سلولی ناتهی باشد")
                S = series[0]
                named = True
            else:
                S, named = scoring_matrix(it, name, v, alpha)
        else:
            S = np.full((R - 1, R - 1), -4.0)
            np.fill_diagonal(S, 5.0)
        existing = truthy(name, opts["ExistingGapAdjust"],
                          "ExistingGapAdjust") \
            if "ExistingGapAdjust" in opts else True
        terminal = truthy(name, opts["TerminalGapAdjust"],
                          "TerminalGapAdjust") \
            if "TerminalGapAdjust" in opts else False
        n = len(seqs)
        clean = [s.replace("-", "") for s in seqs]
        # guide tree: Gonnet (AA) / NUC44 (NT) pairwise
        if tree is not None:
            gP, gD, gleaves, gbranches = tree_parts(name,
                                                    tree)
            if len(gleaves) != n:
                err(name, "درخت راهنما با توالی‌ها نمی‌خواند")
        elif n == 2:
            gP, gD = [[1, 2]], [[0.5, 0.5]]
            gleaves, gbranches = heads, [""]
        else:
            guide_mat, _ = named_matrix(
                it, name,
                "GONNET" if alpha == "AA" else "NUC44",
                alpha)
            gfn = score_fn_of(guide_mat, alpha)
            Dmat = np.zeros((n, n))
            for i in range(n):
                for j in range(i + 1, n):
                    _, a1, a2 = nw_align(clean[i], clean[j],
                                         gfn, 8.0, 8.0)
                    pairs = [(x, y) for x, y in zip(a1, a2)
                             if x != "-" and y != "-"]
                    p = (sum(1 for x, y in pairs if x != y)
                         / len(pairs)) if pairs else 1.0
                    Dmat[i, j] = Dmat[j, i] = p
            guide = call_orig(
                "seqneighjoin", it,
                [Dmat, "equivar", "Reroot", np.array([[0.0]])],
                1)
            gP, gD, gleaves, gbranches = tree_parts(
                name, wrap_tree(guide))
        pat = patristic(gP, gD, n) if n > 1 else \
            np.zeros((1, 1))
        # sequence weights
        weights = np.ones(n)
        if "Weights" in opts:
            wv = opts["Weights"]
            if text_of(wv) is not None or isinstance(wv,
                                                      str):
                wt = text_arg(name, wv, "Weights").upper()
                if wt == "THG":
                    weights = thg_weights(gP, gD, n)
                elif wt == "EQUAL":
                    weights = np.ones(n)
                else:
                    err(name, "Weights یکی از THG و equal "
                              "باشد")
            else:
                weights = arr(name, wv, "Weights").ravel()
                if weights.size != n or np.any(weights <= 0):
                    err(name, "Weights بردار مثبت هم‌طول "
                              "توالی‌ها باشد")
        # delay cutoff
        delayed = []
        cutoff = scalar(name, opts["DelayCutoff"],
                        "DelayCutoff") \
            if "DelayCutoff" in opts else 1.0
        if n > 2 and math.isfinite(cutoff):
            pair_ds = [pat[i, j] for i in range(n)
                       for j in range(i + 1, n)]
            median = float(np.median(pair_ds)) if pair_ds \
                else 0.0
            closest = [min(pat[i, j] for j in range(n)
                           if j != i) for i in range(n)]
            delayed = [i for i in range(n)
                       if closest[i] > cutoff * median]
            if len(delayed) >= n - 1:
                delayed = []
        delayed_set = set(delayed)
        sm_interp = truthy(name, opts["SMInterp"],
                           "SMInterp") \
            if "SMInterp" in opts else True
        max_pat = pat.max() if pat.size else 1.0

        def matrix_for(idx1, idx2):
            if series is None:
                return S
            if len(series) == 1:
                return series[0]
            d = float(np.mean([pat[i, j] for i in idx1
                               for j in idx2]))
            frac = min(1.0, max(0.0,
                                d / max_pat if max_pat > 0
                                else 0.0))
            pos = frac * (len(series) - 1)
            if not sm_interp:
                return series[int(round(pos))]
            lo = int(math.floor(pos))
            hi = min(lo + 1, len(series) - 1)
            t = pos - lo
            return (1 - t) * series[lo] + t * series[hi]

        def merge(c1, c2):
            idx1, al1 = c1
            idx2, al2 = c2
            P = profile_of(al1, alpha,
                           [weights[i] for i in idx1])
            Q = profile_of(al2, alpha,
                           [weights[i] for i in idx2])
            Suse = matrix_for(idx1, idx2)
            legacy = None if named else 8.0
            g1, g2, e1, e2 = gap_specs(
                it, name, opts, Suse, P.shape[1],
                Q.shape[1], legacy)
            _, H1, H2, _ = prof_align_core(
                P, Q, Suse, g1, g2, e1, e2,
                existing, terminal)
            h1 = [int(x) for x in H1.ravel()]
            h2 = [int(x) for x in H2.ravel()]

            def expand(aligned, h):
                return ["".join(s[k - 1] if k > 0 else "-"
                                for k in h)
                        for s in aligned]
            return (idx1 + idx2,
                    expand(al1, h1) + expand(al2, h2))

        root = to_nested(gP, gD, gleaves, gbranches)
        if delayed:
            keep = {i + 1 for i in range(n)
                    if i not in delayed_set}
            root, _ = filter_nested(root, keep)

        def align_node(node):
            if node["leaf"]:
                i = node["id"] - 1
                return ([i], [clean[i]])
            clusters = [align_node(child)
                        for child, _ in node["children"]]
            cur = clusters[0]
            for other in clusters[1:]:
                cur = merge(cur, other)
            return cur
        idx, aligned = align_node(root)
        for i in sorted(delayed,
                        key=lambda x: min(
                            pat[x, j] for j in range(n)
                            if j != x)):
            idx, aligned = merge((idx, aligned),
                                 ([i], [clean[i]]))
        out = [""] * n
        for pos, leaf in enumerate(idx):
            out[leaf] = aligned[pos]
        if kind == "struct":
            recs = []
            for rec, s in zip(records, out):
                r2 = dict(rec)
                r2["Sequence"] = s
                recs.append(r2)
            fields = list(records[0].keys()) if records \
                else ["Header", "Sequence"]
            rows = []
            k = 0
            for i in range(shape[0]):
                row_ = []
                for j in range(shape[1]):
                    row_.append(recs[k]); k += 1
                rows.append(row_)
            return StructArray(fields, rows)
        if kind == "string":
            rows = []
            k = 0
            for i in range(shape[0]):
                row_ = []
                for j in range(shape[1]):
                    row_.append(out[k]); k += 1
                rows.append(row_)
            return StringArray(rows)
        if kind == "cell":
            rows = []
            k = 0
            # cell_items order is column-major
            grid = [[None] * shape[1] for _ in range(shape[0])]
            for j in range(shape[1]):
                for i in range(shape[0]):
                    grid[i][j] = out[k]; k += 1
            return CellArray(grid)
        return cell_of(out)

    # ---------- D4: file info / write / URL ----------
    def file_info(name, path, recs, single):
        try:
            st = os.stat(path)
        except OSError as ex:
            err(name, f"فایل یافت نشد: {ex.strerror or ex}")
        mod = datetime.datetime.fromtimestamp(
            st.st_mtime).strftime("%d-%b-%Y %H:%M:%S")
        pairs = [
            ("Filename", os.path.basename(path)),
            ("FilePath", os.path.dirname(
                os.path.abspath(path))),
            ("FileModDate", mod),
            ("FileSize", np.array([[float(st.st_size)]])),
            ("NumberOfEntries",
             np.array([[float(len(recs))]])),
        ]
        if single:
            if len(recs) == 1:
                pairs.append(("Header", recs[0][0]))
                pairs.append(("Length", np.array(
                    [[float(len(recs[0][1]))]])))
            else:
                pairs.append(("Header", ""))
                pairs.append(("Length", np.zeros((0, 0))))
        pairs.append(("NumEntries",
                      np.array([[float(len(recs))]])))
        return struct_of(pairs)

    def records_from_struct(v):
        recs = []
        if isinstance(v, StructArray):
            for r in v.data:
                for rec in r:
                    recs.append((str(rec.get("Header", "")),
                                 str(rec.get("Sequence", "")),
                                 str(rec.get("Quality", ""))))
        return recs

    def b_fastainfo(it, a):
        name = "fastainfo"
        need(name, a, 1, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        st = call_orig("fastaread", it, [path], 1)
        recs = [(h, s) for h, s, _ in
                records_from_struct(st)]
        return file_info(name, path, recs, True)

    def b_fastqinfo(it, a):
        name = "fastqinfo"
        need(name, a, 1, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        st = call_orig("fastqread", it, [path], 1)
        recs = [(h, s) for h, s, _ in
                records_from_struct(st)]
        return file_info(name, path, recs, False)

    def b_fastaread(it, a):
        name = "fastaread"
        need(name, a, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        return call_orig("fastaread", it,
                         [path] + list(a[1:]),
                         it._nout_stack[-1])

    def b_fastqread(it, a):
        name = "fastqread"
        need(name, a, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        return call_orig("fastqread", it,
                         [path] + list(a[1:]),
                         it._nout_stack[-1])

    def b_multialignread(it, a):
        name = "multialignread"
        need(name, a, 1, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        return call_orig("multialignread", it, [path],
                         it._nout_stack[-1])

    def split_append(name, rest):
        append = None
        if len(rest) >= 2 and text_of(rest[-2]) is not None \
                and str(text_of(rest[-2])).lower() \
                == "append":
            append = truthy(name, rest[-1], "Append")
            rest = rest[:-2]
        return rest, append

    def b_fastawrite(it, a):
        name = "fastawrite"
        need(name, a, 2, 4)
        path = text_arg(name, a[0], "File")
        rest, append = split_append(name, list(a[1:]))
        if append is None:
            append = os.path.exists(path)
        if len(rest) == 1:
            recs = [(h, s) for h, s, _ in
                    records_from_struct(rest[0])]
            if not recs:
                err(name, "ساختار Header و Sequence لازم است")
        elif len(rest) == 2:
            seqs = seqs_of(name, rest[1])[0]
            heads = text_items(name, rest[0], "Header")
            if len(heads) != len(seqs):
                err(name, "شمار سربرگ و توالی برابر باشد")
            recs = list(zip(heads, seqs))
        else:
            err(name, "fastawrite(File,Header,Sequence) یا "
                      "fastawrite(File,Struct)")
        lines = []
        for h, s in recs:
            lines.append(f">{h}")
            for k in range(0, max(len(s), 1), 70):
                lines.append(s[k:k + 70])
        try:
            with open(path, "a" if append else "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as ex:
            err(name, f"فایل نوشته نشد: {ex.strerror or ex}")
        return np.array([[float(len(recs))]])

    def b_fastqwrite(it, a):
        name = "fastqwrite"
        need(name, a, 2, 6)
        path = text_arg(name, a[0], "File")
        rest, append = split_append(name, list(a[1:]))
        if append is None:
            append = os.path.exists(path)
        if len(rest) == 1:
            recs = records_from_struct(rest[0])
            if not recs:
                err(name, "ساختار Header و Sequence و "
                          "Quality لازم است")
        elif len(rest) == 3:
            seqs = seqs_of(name, rest[1])[0]
            heads = text_items(name, rest[0], "Header")
            quals = text_items(name, rest[2], "Quality")
            if not (len(heads) == len(seqs) == len(quals)):
                err(name, "شمار سربرگ و توالی و کیفیت "
                          "برابر باشد")
            recs = list(zip(heads, seqs, quals))
        else:
            err(name, "fastqwrite(File,Struct) یا "
                      "fastqwrite(File,Header,Sequence,"
                      "Quality)")
        lines = []
        for h, s, q in recs:
            if len(q) != len(s):
                err(name, "طول کیفیت با توالی برابر باشد")
            lines += [f"@{h}", s, "+", q]
        try:
            with open(path, "a" if append else "w",
                      encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError as ex:
            err(name, f"فایل نوشته نشد: {ex.strerror or ex}")
        return np.array([[float(len(recs))]])

    # ---------- D6: hmmgenerate ----------
    def b_hmmgenerate(it, a):
        name = "hmmgenerate"
        need(name, a, 3)
        length = int(scalar(name, a[0], "len"))
        trans = arr(name, a[1], "trans")
        emis = arr(name, a[2], "emis")
        opts = opts_of(name, a[3:], ["Symbols",
                                     "Statenames"])
        if length < 0 or trans.shape[0] != trans.shape[1] \
                or emis.shape[0] != trans.shape[0]:
            err(name, "ابعاد trans و emis نادرست است")
        for M, what in ((trans, "trans"), (emis, "emis")):
            if np.any(M < 0) or np.any(
                    np.abs(M.sum(axis=1) - 1) > 1e-6):
                err(name, f"سطرهای {what} احتمال باشند")
        rng = getattr(it, "_rng", None)
        if rng is None:
            rng = np.random.default_rng()

        def draw(probs):
            u = float(rng.random())
            c = 0.0
            for idx, p in enumerate(probs):
                c += p
                if u < c:
                    return idx
            return len(probs) - 1
        state = 0
        seq, states = [], []
        for _ in range(length):
            state = draw(trans[state])
            states.append(state + 1)
            seq.append(draw(emis[state]) + 1)

        def labelled(opts_key, values, count):
            if opts_key not in opts:
                return row(values)
            v = opts[opts_key]
            items = cell_items(v)
            if items is not None:
                if len(items) < count:
                    err(name, f"{opts_key} شمار درست ندارد")
                return cell_of([items[s - 1]
                                for s in values])
            if isinstance(v, StringArray):
                items = [str(x) for r in v.data for x in r]
                return StringArray(
                    [[items[s - 1] for s in values]])
            t = text_arg(name, v, opts_key)
            if len(t) < count:
                err(name, f"{opts_key} شمار درست ندارد")
            return "".join(t[s - 1] for s in values)
        return multi_out(it, [
            labelled("Symbols", seq, emis.shape[1]),
            labelled("Statenames", states,
                     trans.shape[0])])

    # ---------- D7: dnds ----------
    def b_dnds(it, a):
        name = "dnds"
        need(name, a, 2)
        s1 = seq_of(name, a[0], "SeqNT1").replace("U", "T")
        s2 = seq_of(name, a[1], "SeqNT2").replace("U", "T")
        opts = opts_of(name, a[2:], ["GeneticCode",
                                     "Verbose", "Method"])
        method = text_arg(name, opts.get("Method", "NG"),
                          "Method").strip().upper()
        if method in ("LWL", "PBL"):
            err(name, f"روش {method} در این خانه نیست؛ "
                      "NG هست و LWL و PBL ماندهٔ کاتالوگ است")
        if method != "NG":
            err(name, f"روش '{method}' شناخته نیست")
        if "Verbose" in opts:
            truthy(name, opts["Verbose"], "Verbose")
        code = opts.get("GeneticCode", np.array([[1.0]]))
        if text_of(code) is not None \
                and str(text_of(code)).strip().isdigit():
            code = np.array([[float(text_of(code))]])
        gstruct = call_orig("geneticcode", it, [code], 1)
        cmap = fields_of(gstruct)
        if len(s1) != len(s2) or len(s1) % 3 != 0:
            err(name, "توالی‌ها هم‌طول و مضرب سه باشند")

        def sites(codon):
            aa = cmap[codon]
            tot = 0.0
            for pos in range(3):
                syn = 0
                for base in NT4:
                    if base == codon[pos]:
                        continue
                    mut = codon[:pos] + base + codon[pos + 1:]
                    if cmap[mut] == aa:
                        syn += 1
                tot += syn / 3
            return tot

        def diffs(c1, c2):
            ds = [i for i in range(3) if c1[i] != c2[i]]
            if not ds:
                return 0.0, 0.0
            sd = nd = 0.0
            paths = list(itertools.permutations(ds))
            for path in paths:
                cur = list(c1)
                for pos in path:
                    before = cmap["".join(cur)]
                    cur[pos] = c2[pos]
                    after = cmap["".join(cur)]
                    if before == after:
                        sd += 1
                    else:
                        nd += 1
            return sd / len(paths), nd / len(paths)
        S = N = Sd = Nd = 0.0
        for k in range(0, len(s1), 3):
            c1, c2 = s1[k:k + 3], s2[k:k + 3]
            if any(c not in NT4 for c in c1 + c2):
                continue
            if cmap[c1] == "*" or cmap[c2] == "*":
                continue
            ss = (sites(c1) + sites(c2)) / 2
            S += ss
            N += 3 - ss
            sd, nd = diffs(c1, c2)
            Sd += sd
            Nd += nd

        def jc(p):
            if p >= 0.75:
                return float("nan")
            return -0.75 * math.log(max(
                2.220446049250313e-16, 1 - 4 * p / 3))

        def var(p, sites_):
            if sites_ <= 0 or p >= 0.75:
                return float("nan")
            return p * (1 - p) / ((1 - 4 * p / 3) ** 2
                                  * sites_)
        dn = jc(Nd / N) if N > 0 else float("nan")
        ds = jc(Sd / S) if S > 0 else float("nan")
        vdn = var(Nd / N, N) if N > 0 else float("nan")
        vds = var(Sd / S, S) if S > 0 else float("nan")
        return multi_out(it, [
            np.array([[dn]]), np.array([[ds]]),
            np.array([[vdn]]), np.array([[vds]])])

    # ---------- D4/D8: PDB / Ramachandran ----------
    AA3 = {
        "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D",
        "CYS": "C", "GLN": "Q", "GLU": "E", "GLY": "G",
        "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
        "MET": "M", "PHE": "F", "PRO": "P", "SER": "S",
        "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
        "SEC": "U", "PYL": "O",
    }
    ATOM_FIELDS = ["AtomSerNo", "AtomName", "altLoc",
                   "resName", "chainID", "resSeq", "iCode",
                   "X", "Y", "Z", "occupancy", "tempFactor",
                   "element", "segID", "charge",
                   "AtomNameStruct"]

    def atom_name_struct(rec):
        nm = str(rec.get("AtomName", "")).strip()
        element = str(rec.get("element", "")).strip()
        chem = element if element else (
            nm[0] if nm else "")
        remote = nm[1] if len(nm) > 1 else ""
        branch = nm[2:] if len(nm) > 2 else ""
        return struct_of([("chemSymbol", chem),
                          ("remoteInd", remote),
                          ("branch", branch)])

    def enrich_pdb(v, text=None):
        f = fields_of(v)
        if f is None or "Model" not in f:
            return v
        extra = {"Atom": [], "HeterogenAtom": []}
        records = {"Obsolete": [], "Heterogen": [],
                   "HeterogenName": []}
        if text is not None:
            for line in text.splitlines():
                rec = line[:6].strip()
                if rec in ("ATOM", "HETATM"):
                    seg = line[72:76].strip() \
                        if len(line) > 72 else ""
                    charge = line[78:80].strip() \
                        if len(line) > 78 else ""
                    extra["Atom" if rec == "ATOM"
                          else "HeterogenAtom"].append(
                              (seg, charge))
                elif rec == "OBSLTE":
                    records["Obsolete"].append(line.strip())
                elif rec == "HET":
                    records["Heterogen"].append(line.strip())
                elif rec == "HETNAM":
                    records["HeterogenName"].append(
                        line.strip())
        mf = fields_of(f["Model"])
        model_pairs = []
        for key in ("Atom", "HeterogenAtom"):
            sa = mf.get(key)
            recs = []
            if isinstance(sa, StructArray):
                flat = [rec for r in sa.data for rec in r]
                for i, rec in enumerate(flat):
                    r2 = dict(rec)
                    if "segID" not in r2:
                        r2["segID"] = extra[key][i][0] \
                            if i < len(extra[key]) else ""
                    if "charge" not in r2:
                        r2["charge"] = extra[key][i][1] \
                            if i < len(extra[key]) else ""
                    if "AtomNameStruct" not in r2:
                        r2["AtomNameStruct"] = \
                            atom_name_struct(r2)
                    recs.append(r2)
            model_pairs.append(
                (key, struct_array(ATOM_FIELDS, recs)))
            if key == "Atom":
                model_pairs.append((
                    "AtomSD",
                    struct_array(ATOM_FIELDS, [])))
                model_pairs.append((
                    "AnisotropicTemp",
                    struct_array(ATOM_FIELDS, [])))
                model_pairs.append((
                    "AnisotropicTempSD",
                    struct_array(ATOM_FIELDS, [])))
                model_pairs.append(("Terminal",
                                    cell_of([])))
        pairs = []
        for k, val in f.items():
            if k == "Model":
                for rk, rv in records.items():
                    if rk not in f:
                        pairs.append((rk, cell_of(rv)))
                pairs.append(("Model",
                              struct_of(model_pairs)))
            elif k == "Sequence":
                sf = fields_of(val)
                if sf is not None and "Sequence" not in sf:
                    res_cells = cell_items(
                        sf.get("ResidueNames")) or []
                    seqs = []
                    for cell in res_cells:
                        residues = cell_items(cell) or []
                        seqs.append("".join(
                            AA3.get(str(r).upper(), "X")
                            for r in residues))
                    spairs = list(sf.items())
                    spairs.append(("Sequence",
                                   cell_of(seqs)))
                    pairs.append((k, struct_of(spairs)))
                else:
                    pairs.append((k, val))
            else:
                pairs.append((k, val))
        return struct_of(pairs)

    def b_pdbread(it, a):
        name = "pdbread"
        need(name, a, 1)
        path = strip_file_url(
            name, text_arg(name, a[0], "File"))
        v = call_orig("pdbread", it,
                      [path] + list(a[1:]), 1)
        text = None
        try:
            with open(path, encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
        except OSError:
            pass
        return enrich_pdb(v, text)

    def b_pdbwrite(it, a):
        name = "pdbwrite"
        need(name, a, 2, 2)
        lines = call_orig("pdbwrite", it, a, 1)
        items = cell_items(lines)
        if items is not None:
            return "\n".join(str(x) for x in items)
        return str(lines)

    def b_pdbtransform(it, a):
        v = call_orig("pdbtransform", it, a, 1)
        return enrich_pdb(v)

    def b_pdbsuperpose(it, a):
        outs = call_orig("pdbsuperpose", it, a, 3)
        return multi_out(it, [enrich_pdb(outs[0]),
                              outs[1], outs[2]])

    def dihedral(p1, p2, p3, p4):
        b1, b2, b3 = p2 - p1, p3 - p2, p4 - p3
        n1 = np.cross(b1, b2)
        n2 = np.cross(b2, b3)
        if np.linalg.norm(n1) == 0 \
                or np.linalg.norm(n2) == 0:
            return float("nan")
        n1 = n1 / np.linalg.norm(n1)
        n2 = n2 / np.linalg.norm(n2)
        m = np.cross(n1, b2 / np.linalg.norm(b2))
        return math.degrees(math.atan2(np.dot(m, n2),
                                       np.dot(n1, n2)))

    def b_ramachandran(it, a):
        name = "ramachandran"
        need(name, a, 1)
        opts = opts_of(name, a[1:], [
            "Chain", "Plot", "Model", "Glycine",
            "Regions", "RegionDef"])
        if isinstance(a[0], StructArray):
            pdb = enrich_pdb(a[0])
        else:
            path = strip_file_url(
                name, text_arg(name, a[0], "File"))
            if not os.path.exists(path):
                err(name, "شناسهٔ PDB برخط پشتیبانی نمی‌شود؛ "
                          "فایل یا ساختار بدهید")
            args = [path]
            if "Model" in opts:
                args += ["ModelNum", opts["Model"]]
            pdb = b_pdbread(it, args)
        f = fields_of(pdb)
        mf = fields_of(f["Model"]) if f else None
        if mf is None:
            err(name, "ساختار PDB با میدان Model لازم است")
        chains_wanted = None
        if "Chain" in opts:
            items = cell_items(opts["Chain"])
            if items is not None:
                chains_wanted = [str(x) for x in items]
            else:
                t = text_arg(name, opts["Chain"], "Chain")
                chains_wanted = None if t.lower() == "all" \
                    else [t]
        residues = {}
        order = []
        sa = mf.get("Atom")
        if isinstance(sa, StructArray):
            for r in sa.data:
                for rec in r:
                    chain = str(rec.get("chainID", ""))
                    if chains_wanted is not None \
                            and chain not in chains_wanted:
                        continue
                    resseq = int(float(np.asarray(
                        rec["resSeq"]).ravel()[0]))
                    key = (chain, resseq)
                    if key not in residues:
                        residues[key] = {
                            "resName": str(rec.get(
                                "resName", "")),
                            "atoms": {}}
                        order.append(key)
                    residues[key]["atoms"][str(rec.get(
                        "AtomName", "")).strip()] = np.array([
                            float(np.asarray(rec[k])
                                  .ravel()[0])
                            for k in ("X", "Y", "Z")])
        by_chain = {}
        for key in order:
            by_chain.setdefault(key[0], []).append(key)
        fields = ["Angles", "ResidueNum", "ResidueName",
                  "Chain", "HPoints", "Phi", "Psi", "Omega"]
        records = []
        for chain, keys in by_chain.items():
            keys = sorted(keys, key=lambda k: k[1])
            nums = [k[1] for k in keys]
            lo = min(nums)
            start = lo if lo <= 0 else 1
            span = list(range(start, max(nums) + 1))
            present = {k[1]: residues[k] for k in keys}
            angles = np.full((len(span), 3), np.nan)
            names = []
            for row_i, resseq in enumerate(span):
                rec = present.get(resseq)
                names.append(rec["resName"] if rec else "")
                if rec is None:
                    continue
                at = rec["atoms"]
                if not all(k in at for k in ("N", "CA", "C")):
                    continue
                prev = present.get(resseq - 1)
                nxt = present.get(resseq + 1)
                pat = prev["atoms"] if prev else {}
                nat = nxt["atoms"] if nxt else {}
                if "C" in pat:
                    angles[row_i, 0] = dihedral(
                        pat["C"], at["N"], at["CA"], at["C"])
                if "N" in nat:
                    angles[row_i, 1] = dihedral(
                        at["N"], at["CA"], at["C"], nat["N"])
                if "CA" in pat and "C" in pat:
                    angles[row_i, 2] = dihedral(
                        pat["CA"], pat["C"], at["N"],
                        at["CA"])
            records.append({
                "Angles": angles,
                "ResidueNum": col(span),
                "ResidueName": cell_col(names),
                "Chain": chain,
                "HPoints": np.zeros((0, 0)),
                "Phi": angles[:, [0]],
                "Psi": angles[:, [1]],
                "Omega": angles[:, [2]],
            })
        if not records:
            records = [{
                "Angles": np.zeros((0, 3)),
                "ResidueNum": np.zeros((0, 1)),
                "ResidueName": cell_col([]),
                "Chain": "",
                "HPoints": np.zeros((0, 0)),
                "Phi": np.zeros((0, 1)),
                "Psi": np.zeros((0, 1)),
                "Omega": np.zeros((0, 1)),
            }]
        return StructArray(fields, [records])

    # ---------- registration ----------
    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    def override(name, fn, note, arity=None):
        note = "\nگام ۵۸۵: " + note
        help_text = ORIG_HELP.get(name, name)
        if "مثال:" in help_text:
            head, tail = help_text.split("مثال:", 1)
            help_text = head.rstrip() + note \
                + "\nمثال:" + tail
        else:
            help_text = help_text + note
        S[name] = (fn, help_text,
                   arity or ORIG_ARITY.get(name, (-1, 1)),
                   ORIG_CAT.get(name, cat))

    override("phytree", b_phytree,
             "شیء phytree با ویژگی‌های فقط‌خواندنی و "
             "صورت‌های B و D برداری و C و BC و نام گره‌ها.")
    override("seqlinkage", b_seqlinkage,
             "خروجی شیء phytree است.")
    override("seqneighjoin", b_seqneighjoin,
             "خروجی شیء phytree و Reroot پیش‌فرض midpoint "
             "واقعی است؛ Reroot نادرست ترتیب پیوند را نگه "
             "می‌دارد.")
    override("phytreeread", b_phytreeread,
             "خروجی شیء phytree و ورودی file:// پذیرفته "
             "می‌شود.")
    override("phytreewrite", b_phytreewrite,
             "شیء phytree پذیرفته می‌شود.")
    override("seqpdist", b_seqpdist,
             "Hasegawa و Nei-Tamura و function handle و "
             "ماتریس نام‌دار خانه و پیش‌فرض Indels برابر "
             "score و ماتریس پیش‌فرض alignment-score "
             "BLOSUM50 یا NUC44 است.")
    override("multialign", b_multialign,
             "درخت راهنما از Gonnet یا NUC44، ماتریس "
             "نام‌دار و سری ماتریس، DelayCutoff و وزن "
             "THG و equal واقعی است؛ پیش‌فرض امتیاز خانه "
             "برای نگهبان گام ۵۸۲ ماند.")
    override("profalign", b_profalign,
             "ماتریس نام‌دار خانه و GapOpen و ExtendGap "
             "برداری و سلولی و handle پذیرفته می‌شود.")
    override("fastaread", b_fastaread,
             "ورودی file:// پذیرفته می‌شود.")
    override("fastawrite", b_fastawrite,
             "شکست سطر ۷۰ نویسه و افزودن به فایل موجود "
             "پیش‌فرض مستند است؛ Append نادرست بازنویسی "
             "می‌کند.")
    override("fastainfo", b_fastainfo,
             "میدان‌های مستند Filename و FilePath و "
             "NumberOfEntries و Header و Length تک‌ورودی.")
    override("fastqread", b_fastqread,
             "ورودی file:// پذیرفته می‌شود.")
    override("fastqwrite", b_fastqwrite,
             "افزودن به فایل موجود پیش‌فرض مستند است.")
    override("fastqinfo", b_fastqinfo,
             "میدان‌های مستند Filename و FilePath و "
             "NumberOfEntries.")
    override("multialignread", b_multialignread,
             "ورودی file:// پذیرفته می‌شود.")
    override("pdbread", b_pdbread,
             "segID و charge و AtomNameStruct و "
             "Sequence.Sequence و زیرمیدان‌های Model "
             "افزوده شد؛ ورودی file:// پذیرفته می‌شود.")
    override("pdbwrite", b_pdbwrite,
             "خروجی رشتهٔ نویسه‌ای سطرهای PDB است.")
    override("ramachandran", b_ramachandran,
             "ساختار مستند هر زنجیره با Angles و "
             "ResidueNum و ResidueName و Chain و "
             "HPoints و ردیف NaN باقی‌ماندهٔ گمشده؛ "
             "Phi و Psi و Omega نام مستعار ماند.")
    override("pdbtransform", b_pdbtransform,
             "میدان‌های غنی PDB پس از تبدیل نگه داشته "
             "می‌شود.")
    override("pdbsuperpose", b_pdbsuperpose,
             "میدان‌های غنی PDB پس از برهم‌نهی نگه داشته "
             "می‌شود.")
    override("hmmgenerate", b_hmmgenerate,
             "از RNG خانه می‌خواند و rng آن را بذر "
             "می‌کند؛ Symbols و Statenames سلولی و "
             "رشته‌ای و نویسه‌ای است.")
    override("dnds", b_dnds,
             "همهٔ کدهای ژنتیکی خانه و خروجی‌های Vardn "
             "و Vards و Method NG؛ LWL و PBL در پین است.",
             (-1, 4))
    override("get", b_get,
             "ویژگی‌های phytree با get خوانده می‌شود.")
    override("class", b_class, "class درخت phytree است.")
    override("isa", b_isa, "isa درخت phytree است.")
    override("isobject", b_isobject,
             "phytree شیء شمرده می‌شود.")
    override("fieldnames", b_fieldnames,
             "ویژگی‌های مستند phytree فهرست می‌شود.")
    override("properties", b_properties,
             "ویژگی‌های مستند phytree فهرست می‌شود.")
    override("methods", b_methods,
             "روش‌های مستند phytree فهرست می‌شود.")
    override("disp", b_disp,
             "نمایش phytree شمار برگ و شاخه است.")
    override("length", b_length, "طول phytree یک است.")
    override("isempty", b_isempty,
             "phytree بی‌برگ تهی است.")
    override("size", b_size, "اندازهٔ phytree برابر [1 1] است.")
    override("select", b_select,
             "گزینش برگ و شاخهٔ phytree با گزینش منطقی "
             "یا شماره یا نام.")
    override("subtree", b_subtree,
             "زیر‌درخت phytree از شماره یا نام گره.")
    override("pdist", b_pdist,
             "فاصلهٔ patristic برگ‌های phytree.")
    override("cluster", b_cluster,
             "راستی‌آزمایی خوشه‌های phytree؛ هر خوشه "
             "باید clade باشد.")

    reg("prune", b_prune,
        "Tree2 = prune(Tree,Selection)\n"
        "حذف برگ‌ها و شاخه‌های برگزیده از درخت فیلوژنی؛ "
        "گزینش منطقی getbyname یا شمارهٔ گره یا نام است.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "p=prune(t,[1]); s=p.NumLeaves", (-1, 1))
    reg("reroot", b_reroot,
        "Tree2 = reroot(Tree[,Outgroup])\n"
        "ریشه‌یابی midpoint پیش‌فرض یا بر شاخهٔ برون‌گروه؛ "
        "فاصله‌های patristic حفظ می‌شود.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); r=reroot(t); "
        "s=r.NumLeaves", (-1, 1))
    reg("getbyname", b_getbyname,
        "S = getbyname(Tree,Expression)\n"
        "بردار منطقی گره‌های هم‌نام با عبارت منظم "
        "بی‌توجه به بزرگی حرف؛ 'Exact' تطابق دقیق است.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=sum(getbyname(t,'Leaf1'))", (-1, 1))
    reg("getcanonical", b_getcanonical,
        "[Pointers,Distances,Names] = getcanonical(Tree)\n"
        "صورت کانونی درخت؛ برگ‌ها الفبایی و شاخه‌ها به "
        "پهنا و نخستین برگ مرتب‌اند.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "[p,d,n]=getcanonical(t); s=size(p,1)", (-1, 3))
    reg("getnewickstr", b_getnewickstr,
        "Str = getnewickstr(Tree)\n"
        "رشتهٔ Newick درخت فیلوژنی.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=numel(getnewickstr(t))", (-1, 1))
    reg("getmatrix", b_getmatrix,
        "M = getmatrix(Tree)\n"
        "ماتریس رابطهٔ گره‌ها؛ M والد و فرزند طول "
        "شاخه است.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=size(getmatrix(t),1)", (1, 1))
    reg("reorder", b_reorder,
        "Tree2 = reorder(Tree,Order)\n"
        "بازترتیب برگ‌های درخت با جایگشت شماره یا نام.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "r=reorder(t,[3 2 1]); s=r.NumLeaves", (2, 1))
    reg("weights", b_weights,
        "W = weights(Tree)\n"
        "وزن برگ‌های درخت به روش Thompson-Higgins-"
        "Gibson با میانگین یک.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=sum(weights(t))", (1, 1))
    reg("view", b_view,
        "view(Tree[,Selection])\n"
        "نمایش درخت فیلوژنی؛ در این خانه بی‌نمایش "
        "گرافیکی و خود درخت برگردانده می‌شود.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=view(t).NumLeaves", (-1, 1))
    reg("phytreeviewer", b_phytreeviewer,
        "phytreeviewer([Tree|File])\n"
        "بینندهٔ درخت فیلوژنی؛ در این خانه بی‌نمایش "
        "گرافیکی و درخت برگردانده می‌شود.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=phytreeviewer(t).NumLeaves", (-1, 1))
    return S
