"""گام ۵۸۲ — ماندهٔ مستند Bioinformatics Toolbox (لاین ۲).

هستهٔ بیوانفورماتیک پیش‌تر پوشش یافته بود (گام ۴۵۴ و پس از
آن) و دوباره ساخته نشد: در آغاز این لاین ۴٬۵۸۶ builtin بود
و nt2aa و aa2nt و basecount و codoncount و seqprofile و
seqconsensus و nwalign و swalign و localalign و hmmtrain و
hmmdecode و hmmviterbi و restrict و cleave و randseq و
seqmatch و oligoprop و seqshoworfs و seqlogo و molweight و
isoelectric builtin بودند و دست نخوردند. ماندهٔ مستند و
غایب از هجده نام بیشتر بود، پس چرخش به جعبه‌ابزار دیگر
لازم نیامد. این گام بیست‌وپنج نام می‌سازد: seqpdist و
seqdotplot و multialign و profalign و seqinsertgaps و
fastaread و fastawrite و fastainfo و fastqread و fastqwrite
و fastqinfo و multialignread و phytreeread و phytreewrite و
phytree و seqlinkage و seqneighjoin و hmmestimate و
hmmgenerate و dnds و pdbread و pdbwrite و ramachandran و
pdbtransform و pdbsuperpose.

قراردادها از صفحه‌های رسمی MathWorks خوانده شد: seqpdist
با روش پیش‌فرض Jukes-Cantor و فرمول نوکلئوتید
‎-3/4 log(1-4p/3)‎ و آمینواسید ‎-19/20 log(1-20p/19)‎ و
p-distance و alignment-score با
‎(1-score12/score11)(1-score12/score22)‎ و Tajima-Nei و
Kimura و Tamura و Hasegawa و Nei-Tamura و Poisson و Gamma
با a پیش‌فرض ۲ و Indels از score و pairwise-del و
complete-del و PairwiseAlignment با پیش‌فرض وابسته به
برابری طول و Squareform و Alphabet و ScoringMatrix و
GapOpen و ExtendGap با پیش‌فرض برابر GapOpen و خروجی
بردار سطری به ترتیب مثلث پایین؛ multialign با هم‌ترازی
پیش‌رونده و درخت راهنمای neighbor-joining و صورت
multialign(Seqs,Tree)؛ profalign با پروفایل‌های
‎(4 یا 5 یا 20 یا 21) در طول‎ و خروجی ‎(5 یا 21) در طول
تازه‎ با سطر پایانی شکاف و [Prof,H1,H2] و GapOpen و
ExtendGap سلولی {G1,G2}؛ seqdotplot با
seqdotplot(Seq1,Seq2,Window,Number) و خروجی
[Matches,Matrix] ماتریس تنک؛ fastqread با ساختار
Header و Sequence و Quality و صورت سه‌خروجی و blockread
و headeronly و trimheaders؛ seqlinkage با روش‌های single
و complete و average پیش‌فرض (UPGMA) و weighted و
centroid و median؛ seqneighjoin با روش equivar و
فرمول D(n,k) و Reroot پیش‌فرض midpoint؛ phytreeread با
Newick و Nexus و [Tree,Boot] و دودویی‌سازی چندشاخه با
شاخهٔ صفر؛ pdbread با میدان برای هر رکورد PDB و
Model.Atom و pdbwrite با حفظ شمارهٔ سریال اتم؛ و
ramachandran با Chain و Plot و Model و Glycine و Regions.
فرمول‌های Kimura و Tamura و Tajima-Nei و Poisson و Gamma
از تعریف منتشرشدهٔ همان روش‌ها و dnds از شمارش
Nei-Gojobori و pdbsuperpose از Kabsch است. انحراف‌ها در
fuzz582-fa.md کاتالوگ D1 تا D8 دارند. ثبت با glob خودکار
ext_*.py در mr.py است؛ mr.py و aot.py دست نخوردند و هیچ
نام موجودی override نمی‌شود.
"""

import math
import os
import random
import re


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    as_array = H["as_array"]
    multi_out = H["multi_out"]
    name_value = H["name_value"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    cat = "بیوانفورماتیک و توالی"

    AA20 = "ARNDCQEGHILKMFPSTWYV"
    NT4 = "ACGT"
    CODON_AA = {}
    _b1 = "T" * 16 + "C" * 16 + "A" * 16 + "G" * 16
    _b2 = "TTTTCCCCAAAAGGGG" * 4
    _b3 = "TCAG" * 16
    _aas = ("FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSS"
            "RRVVVVAAAADDEEGGGG")
    for _c, _a in zip((a + b + c for a, b, c in
                       zip(_b1, _b2, _b3)), _aas):
        CODON_AA[_c] = _a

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
                v, (StructArray, CellArray)):
            err(name, f"{what} آرایهٔ عددی باشد")
        a = as_array(v)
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
        """Return (seqs, headers, kind)."""
        if isinstance(v, StructArray):
            seqs, heads = [], []
            for r in v.data:
                for rec in r:
                    if "Sequence" not in rec:
                        err(name, "ساختار میدان Sequence ندارد")
                    seqs.append(seq_of(name, rec["Sequence"]))
                    heads.append(str(rec.get(
                        "Header", rec.get("Name", ""))))
            return seqs, heads, "struct"
        items = cell_items(v)
        if items is not None:
            seqs, heads = [], []
            for it in items:
                f = fields_of(it)
                if f is not None:
                    seqs.append(seq_of(name, it))
                    heads.append(str(f.get("Header", "")))
                else:
                    seqs.append(seq_of(name, it))
                    heads.append("")
            return seqs, heads, "cell"
        if isinstance(v, StringArray):
            seqs = [str(x).upper() for r in v.data for x in r]
            return seqs, [""] * len(seqs), "string"
        t = v if isinstance(v, str) else text_of(v)
        if t is not None:
            return [seq_of(name, v)], [""], "char"
        err(name, "توالی‌ها سلول یا ساختار یا رشته باشند")

    def names_of(name, v, n):
        if isinstance(v, StructArray):
            names = []
            for r in v.data:
                for rec in r:
                    names.append(str(rec.get(
                        "Header", rec.get("Name", ""))))
        else:
            items = cell_items(v)
            if items is not None:
                names = [text_arg(name, x, "نام") for x in items]
            elif isinstance(v, StringArray):
                names = [str(x) for r in v.data for x in r]
            else:
                names = [text_arg(name, v, "نام")]
        if len(names) != n:
            err(name, f"شمار نام‌ها {n} باشد")
        if len(set(names)) != n:
            err(name, "نام‌ها یکتا باشند")
        return names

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

    # ---------- alignment core ----------
    def nw_align(s1, s2, score_fn, gap_open=8.0,
                 gap_extend=None, terminal_free=False):
        """Affine global alignment; returns (score, a1, a2)."""
        if gap_extend is None:
            gap_extend = gap_open
        n, m = len(s1), len(s2)
        NEG = -1e18
        M = np.full((n + 1, m + 1), NEG)
        Ix = np.full((n + 1, m + 1), NEG)  # gap in s2
        Iy = np.full((n + 1, m + 1), NEG)  # gap in s1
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
            # best end on last row/col
            cand = [(M[n, j], n, j) for j in range(m + 1)] + \
                   [(M[i, m], i, m) for i in range(n + 1)]
            best, i, j = max(cand)
        else:
            best, i, j = M[n, m], n, m
        a1, a2 = [], []
        state = 0  # 0 = M, 1 = Ix (gap in s2), 2 = Iy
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

    def simple_score(alpha):
        def f(a, b):
            return 5.0 if a == b else -4.0
        return f

    def matrix_score(name, mat, alpha):
        order = NT4 if alpha == "NT" else AA20
        if mat.shape[0] != mat.shape[1] or \
                mat.shape[0] < len(order):
            err(name, "ScoringMatrix با الفبا نمی‌خواند")
        idx = {c: i for i, c in enumerate(order)}

        def f(a, b):
            if a in idx and b in idx:
                return float(mat[idx[a], idx[b]])
            return 5.0 if a == b else -4.0
        return f

    def scoring_of(name, opts, alpha):
        if "ScoringMatrix" not in opts:
            return simple_score(alpha), None
        v = opts["ScoringMatrix"]
        if isinstance(v, str) or text_of(v) is not None:
            err(name, "ماتریس امتیاز نام‌دار پشتیبانی نمی‌شود؛ "
                      "ماتریس عددی بدهید")
        mat = arr(name, v, "ScoringMatrix")
        return matrix_score(name, mat, alpha), mat

    # ---------- seqpdist ----------
    def pair_sites(s1, s2, indels):
        pairs = list(zip(s1, s2))
        if indels == "pairwise-del":
            pairs = [(a, b) for a, b in pairs
                     if a != "-" and b != "-"]
        return pairs

    def dist_pair(name, s1, s2, method, indels, alpha,
                  optargs, score_fn, gap_open, bg):
        pairs = pair_sites(s1, s2, indels)
        if not pairs:
            return float("nan")
        diff = [(a, b) for a, b in pairs if a != b]
        p = len(diff) / len(pairs)
        eps = 2.220446049250313e-16
        if method == "p-distance":
            return p
        if method == "jukes-cantor":
            if alpha == "NT":
                return -0.75 * math.log(max(eps, 1 - 4 * p / 3))
            return -0.95 * math.log(max(eps, 1 - 20 * p / 19))
        if method == "poisson":
            return -math.log(max(eps, 1 - p))
        if method == "gamma":
            a_par = 2.0 if optargs is None else float(
                np.asarray(optargs).ravel()[0])
            if a_par <= 0:
                err(name, "OptArgs گاما مثبت باشد")
            return a_par * ((max(eps, 1 - p)) ** (-1 / a_par)
                            - 1)
        if method == "alignment-score":
            def self_score(s):
                return sum(score_fn(c, c) for c in s
                           if c != "-")
            s12 = 0.0
            for a, b in pairs:
                if a == "-" or b == "-":
                    s12 -= gap_open
                else:
                    s12 += score_fn(a, b)
            s11, s22 = self_score(s1), self_score(s2)
            if s11 <= 0 or s22 <= 0 or s12 >= min(s11, s22) \
                    and s12 >= max(s11, s22):
                return 0.0
            d = (1 - s12 / s11) * (1 - s12 / s22)
            return max(0.0, d)
        # nucleotide-only methods
        if alpha != "NT":
            err(name, f"روش {method} فقط نوکلئوتیدی است")
        trans = {("A", "G"), ("G", "A"), ("C", "T"),
                 ("T", "C"), ("C", "U"), ("U", "C")}
        clean = [(a.replace("U", "T"), b.replace("U", "T"))
                 for a, b in pairs
                 if a in "ACGTU" and b in "ACGTU"]
        if not clean:
            return float("nan")
        L = len(clean)
        P = sum(1 for a, b in clean
                if (a, b) in trans) / L
        Q = sum(1 for a, b in clean
                if a != b and (a, b) not in trans) / L
        pp = P + Q
        if method == "kimura":
            arg = (1 - 2 * P - Q) * math.sqrt(max(0.0, 1 - 2 * Q))
            return -0.5 * math.log(max(eps, arg))
        if method == "tamura":
            if optargs is not None:
                theta = float(np.asarray(optargs).ravel()[0])
            else:
                theta = bg[1] + bg[3]  # gC + gT? GC = C+G
                theta = bg[1] + bg[2]
            h = 2 * theta * (1 - theta)
            if h <= 0:
                return -0.5 * math.log(max(eps, 1 - 2 * Q))
            return (-h * math.log(max(eps, 1 - P / h - Q))
                    - 0.5 * (1 - h)
                    * math.log(max(eps, 1 - 2 * Q)))
        if method == "tajima-nei":
            g = bg
            xij = {}
            for a, b in clean:
                if a != b:
                    key = tuple(sorted((a, b)))
                    xij[key] = xij.get(key, 0) + 1
            csum = 0.0
            gmap = dict(zip(NT4, g))
            for (a, b), cnt in xij.items():
                x = cnt / L
                if gmap[a] > 0 and gmap[b] > 0:
                    csum += x * x / (2 * gmap[a] * gmap[b])
            b_par = 0.5 * (1 - sum(x * x for x in g)
                           + (pp * pp / csum if csum > 0
                              else 0.0))
            if b_par <= 0:
                return float("nan")
            return -b_par * math.log(max(eps, 1 - pp / b_par))
        err(name, f"روش {method} پشتیبانی نمی‌شود")

    def b_seqpdist(it, a):
        name = "seqpdist"
        need(name, a, 1)
        seqs, heads, kind = seqs_of(name, a[0])
        if len(seqs) < 2:
            err(name, "دست‌کم دو توالی لازم است")
        opts = opts_of(name, a[1:], [
            "Method", "Indels", "OptArgs", "PairwiseAlignment",
            "UseParallel", "Squareform", "Alphabet",
            "ScoringMatrix", "Scale", "GapOpen", "ExtendGap"])
        method = text_arg(name, opts.get("Method",
                                         "Jukes-Cantor"),
                          "Method").strip().lower()
        aliases = {"p": "p-distance", "jukes-cantor":
                   "jukes-cantor", "jc": "jukes-cantor"}
        method = aliases.get(method, method)
        if method in ("hasegawa", "nei-tamura"):
            err(name, f"روش {method} پشتیبانی نمی‌شود")
        if method not in ("p-distance", "jukes-cantor",
                          "alignment-score", "tajima-nei",
                          "kimura", "tamura", "poisson",
                          "gamma"):
            err(name, f"روش '{method}' شناخته نیست")
        indels = text_arg(name, opts.get("Indels",
                                         "pairwise-del"),
                          "Indels").strip().lower()
        indels = {"pairwise-delete": "pairwise-del",
                  "pair": "pairwise-del",
                  "complete-delete": "complete-del"}.get(
                      indels, indels)
        if indels not in ("score", "pairwise-del",
                          "complete-del"):
            err(name, "Indels یکی از score و pairwise-del و "
                      "complete-del باشد")
        alpha = alphabet_of(name, seqs, opts.get("Alphabet"))
        score_fn, mat = scoring_of(name, opts, alpha)
        gap_open = scalar(name, opts["GapOpen"], "GapOpen") \
            if "GapOpen" in opts else 8.0
        gap_ext = scalar(name, opts["ExtendGap"], "ExtendGap") \
            if "ExtendGap" in opts else gap_open
        scale = scalar(name, opts["Scale"], "Scale") \
            if "Scale" in opts else 1.0
        optargs = None
        if "OptArgs" in opts:
            optargs = arr(name, opts["OptArgs"], "OptArgs")
        # background frequencies
        if optargs is not None and optargs.size == 4 and \
                method in ("tajima-nei",):
            bg = list(optargs.ravel())
        else:
            counts = [0.0] * 4
            for s in seqs:
                for ch in s:
                    if ch in NT4:
                        counts[NT4.index(ch)] += 1
            tot = sum(counts) or 1.0
            bg = [c / tot for c in counts]
        equal_len = len({len(s) for s in seqs}) == 1
        pair_align = truthy(name, opts["PairwiseAlignment"],
                            "PairwiseAlignment") \
            if "PairwiseAlignment" in opts else not equal_len
        work = list(seqs)
        if indels == "complete-del":
            if not equal_len:
                err(name, "complete-del هم‌ترازی هم‌طول می‌خواهد")
            keep = [j for j in range(len(work[0]))
                    if all(s[j] != "-" for s in work)]
            work = ["".join(s[j] for j in keep) for s in work]
            indels_eff = "pairwise-del"
        else:
            indels_eff = indels
        m = len(seqs)
        D = np.zeros((m, m))
        for j in range(m):
            for i in range(j + 1, m):
                s1, s2 = work[i], work[j]
                if pair_align:
                    _, s1, s2 = nw_align(
                        s1.replace("-", ""), s2.replace("-", ""),
                        score_fn, gap_open, gap_ext)
                elif len(s1) != len(s2):
                    err(name, "توالی‌های ناهم‌طول "
                              "PairwiseAlignment می‌خواهند")
                d = dist_pair(name, s1, s2, method, indels_eff,
                              alpha, optargs, score_fn,
                              gap_open, bg)
                D[i, j] = D[j, i] = d * scale
        if "Squareform" in opts and truthy(
                name, opts["Squareform"], "Squareform"):
            return D
        vals = [D[i, j] for j in range(m)
                for i in range(j + 1, m)]
        return row(vals)

    # ---------- seqdotplot ----------
    def b_seqdotplot(it, a):
        name = "seqdotplot"
        need(name, a, 2, 4)
        s1 = seq_of(name, a[0], "Seq1")
        s2 = seq_of(name, a[1], "Seq2")
        window = int(scalar(name, a[2], "Window")) \
            if len(a) > 2 else 1
        number = int(scalar(name, a[3], "Number")) \
            if len(a) > 3 else 1
        if window < 1 or number < 1 or number > window:
            err(name, "Window و Number نادرست‌اند")
        n, m = len(s1), len(s2)
        mat = np.zeros((n, m))
        for i in range(n - window + 1):
            for j in range(m - window + 1):
                hits = sum(1 for k in range(window)
                           if s1[i + k] == s2[j + k])
                if hits >= number:
                    mat[i, j] = 1.0
        return multi_out(it, [np.array([[float(mat.sum())]]),
                              SparseArray(mat)])

    # ---------- seqinsertgaps ----------
    def b_seqinsertgaps(it, a):
        name = "seqinsertgaps"
        need(name, a, 2, 2)
        seq = seq_of(name, a[0], "SeqNT")
        aligned = seq_of(name, a[1], "SeqAAAligned")
        nongap = sum(1 for c in aligned if c != "-")
        if len(seq) == 3 * nongap:
            unit = 3
        elif len(seq) == nongap:
            unit = 1
        else:
            err(name, "طول توالی با هم‌ترازی نمی‌خواند")
        out, pos = [], 0
        for c in aligned:
            if c == "-":
                out.append("-" * unit)
            else:
                out.append(seq[pos:pos + unit])
                pos += unit
        return "".join(out)

    # ---------- profalign ----------
    def profile_of(seqs, alpha):
        order = NT4 if alpha == "NT" else AA20
        L = len(seqs[0]) if seqs else 0
        P = np.zeros((len(order) + 1, L))
        idx = {c: i for i, c in enumerate(order)}
        for s in seqs:
            for j, c in enumerate(s):
                if c == "-":
                    P[-1, j] += 1
                elif c in idx:
                    P[idx[c], j] += 1
                elif alpha == "NT" and c == "U":
                    P[idx["T"], j] += 1
        return P

    def prof_align(name, P, Q, score_mat, gap1, gap2,
                   ext1, ext2, existing=True,
                   terminal=False):
        R = P.shape[0]
        n, m = P.shape[1], Q.shape[1]
        S = np.zeros((R, R))
        S[:R - 1, :R - 1] = score_mat
        fp = P / np.maximum(P.sum(axis=0, keepdims=True), 1e-12)
        fq = Q / np.maximum(Q.sum(axis=0, keepdims=True), 1e-12)
        col_score = fp.T @ S @ fq  # n x m
        gap_frac_p = fp[-1] if R > 1 else np.zeros(n)
        gap_frac_q = fq[-1] if R > 1 else np.zeros(m)

        def open_p(i):  # gap in Q opposite P column i (0-based)
            return gap2 * (1 - gap_frac_p[i]) if existing \
                else gap2

        def open_q(j):
            return gap1 * (1 - gap_frac_q[j]) if existing \
                else gap1
        NEG = -1e18
        M = np.full((n + 1, m + 1), NEG)
        Dd = np.full((n + 1, m + 1), NEG)
        Ix = np.full((n + 1, m + 1), NEG)
        Iy = np.full((n + 1, m + 1), NEG)
        M[0, 0] = Dd[0, 0] = 0.0
        for i in range(1, n + 1):
            Ix[i, 0] = 0.0 if terminal else max(
                max(Dd[i - 1, 0], Iy[i - 1, 0]) - open_p(i - 1),
                Ix[i - 1, 0] - ext2)
            M[i, 0] = Ix[i, 0]
        for j in range(1, m + 1):
            Iy[0, j] = 0.0 if terminal else max(
                max(Dd[0, j - 1], Ix[0, j - 1]) - open_q(j - 1),
                Iy[0, j - 1] - ext1)
            M[0, j] = Iy[0, j]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                Dd[i, j] = M[i - 1, j - 1] \
                    + col_score[i - 1, j - 1]
                Ix[i, j] = max(
                    max(Dd[i - 1, j], Iy[i - 1, j])
                    - open_p(i - 1),
                    Ix[i - 1, j] - ext2)
                Iy[i, j] = max(
                    max(Dd[i, j - 1], Ix[i, j - 1])
                    - open_q(j - 1),
                    Iy[i, j - 1] - ext1)
                M[i, j] = max(Dd[i, j], Ix[i, j], Iy[i, j])
        if terminal:
            cand = [(M[n, j], n, j) for j in range(m + 1)] + \
                   [(M[i, m], i, m) for i in range(n + 1)]
            best, i, j = max(cand)
            # trailing columns become gaps
            tail = []
            ti, tj = i, j
            while ti < n:
                tail.append((ti + 1, 0)); ti += 1
            while tj < m:
                tail.append((0, tj + 1)); tj += 1
        else:
            best, i, j, tail = M[n, m], n, m, []
        pairs = []
        state = 0  # 0=M, 1=Ix, 2=Iy, 3=forced diagonal (Dd)
        while i > 0 or j > 0:
            if state == 3:
                pairs.append((i, j)); i -= 1; j -= 1
                state = 0
            elif state == 1:
                pairs.append((i, 0))
                if abs(Ix[i, j] - (max(Dd[i - 1, j],
                                       Iy[i - 1, j])
                                   - open_p(i - 1))) < 1e-9:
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
                                   - open_q(j - 1))) < 1e-9:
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
        L = len(pairs)
        Prof = np.zeros((R, L))
        H1 = np.zeros(L); H2 = np.zeros(L)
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

    def gap_pair(name, opts, key, default):
        if key not in opts:
            return default, default
        v = opts[key]
        items = cell_items(v)
        if items is not None:
            if len(items) != 2:
                err(name, f"{key} سلول دوتایی باشد")
            return (scalar(name, items[0], key),
                    scalar(name, items[1], key))
        x = scalar(name, v, key)
        return x, x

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
            err(name, "پروفایل 4 یا 5 یا 20 یا 21 سطر داشته باشد")
        alpha = "NT" if max(P.shape[0], Q.shape[0]) <= 5 \
            else "AA"
        if "Alphabet" in opts:
            alpha = text_arg(name, opts["Alphabet"],
                             "Alphabet").upper()
        R = 5 if alpha == "NT" else 21
        def pad(X):
            if X.shape[0] == R:
                return X
            return np.vstack([X, np.zeros((1, X.shape[1]))])
        P, Q = pad(P), pad(Q)
        if "ScoringMatrix" in opts:
            v = opts["ScoringMatrix"]
            if isinstance(v, str) or text_of(v) is not None:
                err(name, "ماتریس امتیاز نام‌دار پشتیبانی "
                          "نمی‌شود؛ ماتریس عددی بدهید")
            S = arr(name, v, "ScoringMatrix")
            if S.shape != (R - 1, R - 1):
                err(name, "ScoringMatrix اندازهٔ درست ندارد")
        else:
            S = np.full((R - 1, R - 1), -4.0)
            np.fill_diagonal(S, 5.0)
        g1, g2 = gap_pair(name, opts, "GapOpen", 8.0)
        e1, e2 = gap_pair(name, opts, "ExtendGap", None) \
            if "ExtendGap" in opts else (g1, g2)
        existing = truthy(name, opts["ExistingGapAdjust"],
                          "ExistingGapAdjust") \
            if "ExistingGapAdjust" in opts else True
        terminal = truthy(name, opts["TerminalGapAdjust"],
                          "TerminalGapAdjust") \
            if "TerminalGapAdjust" in opts else False
        Prof, H1, H2, score = prof_align(
            name, P, Q, S, g1, g2, e1, e2, existing, terminal)
        return multi_out(it, [Prof, H1, H2])

    # ---------- phytree representation ----------
    def tree_struct(pointers, distances, leaf_names,
                    branch_names=None):
        m = len(pointers)
        if branch_names is None:
            branch_names = [""] * m
        P = np.asarray(pointers, dtype=float).reshape(m, 2) \
            if m else np.zeros((0, 2))
        D = np.asarray(distances, dtype=float).reshape(m, 2) \
            if m else np.zeros((0, 2))
        st = struct_of([
            ("NumLeaves", np.array([[float(len(leaf_names))]])),
            ("NumBranches", np.array([[float(m)]])),
            ("NumNodes", np.array(
                [[float(len(leaf_names) + m)]])),
            ("Pointers", P), ("Distances", D),
            ("LeafNames", cell_col(list(leaf_names))),
            ("BranchNames", cell_col(list(branch_names))),
        ])
        f = fields_of(st)
        f["Newick"] = newick_of(pointers, distances,
                                leaf_names, branch_names)
        st.fields.append("Newick")
        return st

    def newick_of(pointers, distances, leaf_names,
                  branch_names=None):
        n = len(leaf_names)
        if not pointers:
            return (leaf_names[0] if leaf_names else "") + ";"

        def render(node):
            if node <= n:
                return leaf_names[node - 1]
            b = node - n - 1
            parts = []
            for k in range(2):
                child = int(pointers[b][k])
                parts.append(f"{render(child)}:"
                             f"{distances[b][k]:.10g}")
            nm = ""
            if branch_names and branch_names[b]:
                nm = str(branch_names[b])
            return "(" + ",".join(parts) + ")" + nm
        return render(n + len(pointers)) + ";"

    def tree_parts(name, v):
        f = fields_of(v)
        if f is None or "Pointers" not in f:
            err(name, "درخت ساختار phytree باشد")
        P = np.asarray(f["Pointers"], dtype=float)
        D = np.asarray(f["Distances"], dtype=float)
        leaves = cell_items(f["LeafNames"]) \
            if "LeafNames" in f else []
        branches = cell_items(f["BranchNames"]) \
            if "BranchNames" in f else [""] * len(P)
        return ([[int(x) for x in r] for r in P],
                [[float(x) for x in r] for r in D],
                [str(x) for x in leaves],
                [str(x) for x in branches])

    def b_phytree(it, a):
        name = "phytree"
        need(name, a, 0, 3)
        if not a:
            return tree_struct([], [], [])
        P = arr(name, a[0], "Pointers")
        if P.ndim != 2 or P.shape[1] != 2:
            err(name, "Pointers ماتریس Mx2 باشد")
        m = P.shape[0]
        D = arr(name, a[1], "Distances") if len(a) > 1 \
            else np.ones((m, 2))
        if D.shape != (m, 2):
            err(name, "Distances ماتریس Mx2 باشد")
        # leaves are node ids 1..N not appearing as branch ids;
        # N inferred: max pointer / branch count relation
        # nodes = N + m, root = N + m
        if len(a) > 2:
            items = cell_items(a[2])
            n = len(items) if items is not None else m + 1
            names = names_of(name, a[2], n)
        else:
            n = m + 1
            names = [f"Leaf{i + 1}" for i in range(n)]
        return tree_struct([[int(x) for x in r] for r in P],
                           [[float(x) for x in r] for r in D],
                           names)

    def dist_matrix_of(name, v):
        a = arr(name, v, "Distances")
        if min(a.shape) == 1:
            vals = a.ravel()
            m = len(vals)
            n = int(round((1 + math.sqrt(1 + 8 * m)) / 2))
            if n * (n - 1) // 2 != m:
                err(name, "بردار فاصله طول مثلثی ندارد")
            D = np.zeros((n, n))
            k = 0
            for j in range(n):
                for i in range(j + 1, n):
                    D[i, j] = D[j, i] = vals[k]; k += 1
            return D
        if a.shape[0] != a.shape[1]:
            err(name, "Distances مربعی یا بردار باشد")
        return (a + a.T) / 2

    def b_seqlinkage(it, a):
        name = "seqlinkage"
        need(name, a, 1, 3)
        D0 = dist_matrix_of(name, a[0])
        n = D0.shape[0]
        if n < 2:
            err(name, "دست‌کم دو نمونه لازم است")
        method = "average"
        names = None
        rest = list(a[1:])
        if rest and (isinstance(rest[0], str)
                     or text_of(rest[0]) is not None):
            method = text_arg(name, rest.pop(0),
                              "Method").lower()
        if rest:
            names = names_of(name, rest.pop(0), n)
        if rest:
            opts = opts_of(name, rest, ["Method"])
            if "Method" in opts:
                method = text_arg(name, opts["Method"],
                                  "Method").lower()
        if method not in ("single", "complete", "average",
                          "weighted", "centroid", "median"):
            err(name, f"روش '{method}' شناخته نیست")
        if names is None:
            names = [f"Leaf{i + 1}" for i in range(n)]
        # clusters: node id, size, height
        clusters = [{"node": i + 1, "size": 1, "height": 0.0}
                    for i in range(n)]
        D = D0.copy()
        pointers, distances = [], []
        while len(clusters) > 1:
            m = len(clusters)
            best = None
            for i in range(m):
                for j in range(i + 1, m):
                    if best is None or D[i, j] < best[0]:
                        best = (D[i, j], i, j)
            dij, i, j = best
            height = dij / 2
            ci, cj = clusters[i], clusters[j]
            pointers.append([ci["node"], cj["node"]])
            distances.append([height - ci["height"],
                              height - cj["height"]])
            new_node = n + len(pointers)
            keep = [k for k in range(m) if k not in (i, j)]
            newD = np.zeros((len(keep) + 1, len(keep) + 1))
            for x, kx in enumerate(keep):
                for y, ky in enumerate(keep):
                    newD[x, y] = D[kx, ky]
            for x, kx in enumerate(keep):
                dik, djk = D[i, kx], D[j, kx]
                ni, nj = ci["size"], cj["size"]
                if method == "single":
                    duk = min(dik, djk)
                elif method == "complete":
                    duk = max(dik, djk)
                elif method == "average":
                    duk = (ni * dik + nj * djk) / (ni + nj)
                elif method == "weighted":
                    duk = 0.5 * (dik + djk)
                elif method == "centroid":
                    v = (ni * dik ** 2 + nj * djk ** 2) \
                        / (ni + nj) \
                        - ni * nj / (ni + nj) ** 2 * dij ** 2
                    duk = math.sqrt(max(0.0, v))
                else:  # median
                    v = 0.5 * dik ** 2 + 0.5 * djk ** 2 \
                        - 0.25 * dij ** 2
                    duk = math.sqrt(max(0.0, v))
                newD[x, -1] = newD[-1, x] = duk
            clusters = [clusters[k] for k in keep] + [{
                "node": new_node,
                "size": ci["size"] + cj["size"],
                "height": height}]
            D = newD
        return tree_struct(pointers, distances, names)

    def b_seqneighjoin(it, a):
        name = "seqneighjoin"
        need(name, a, 1)
        D0 = dist_matrix_of(name, a[0])
        n = D0.shape[0]
        if n < 3:
            err(name, "دست‌کم سه نمونه لازم است")
        method, names, rest = "equivar", None, list(a[1:])
        if rest and (isinstance(rest[0], str)
                     or text_of(rest[0]) is not None) \
                and text_of(rest[0]) is not None:
            # method or names? method is a known word
            t = text_arg(name, rest[0], "Method").lower()
            if t in ("equivar", "firstorder"):
                method = t; rest.pop(0)
        if rest and not (isinstance(rest[0], str)
                         or text_of(rest[0]) is not None):
            names = names_of(name, rest.pop(0), n)
        elif rest and cell_items(rest[0]) is not None:
            names = names_of(name, rest.pop(0), n)
        elif rest and isinstance(rest[0], StructArray):
            names = names_of(name, rest.pop(0), n)
        if rest:
            opts = opts_of(name, rest, ["Reroot", "Method"])
            if "Method" in opts:
                method = text_arg(name, opts["Method"],
                                  "Method").lower()
        if method not in ("equivar", "firstorder"):
            err(name, f"روش '{method}' شناخته نیست")
        if names is None:
            names = [f"Leaf{i + 1}" for i in range(n)]
        clusters = [i + 1 for i in range(n)]
        D = D0.copy()
        pointers, distances = [], []
        while len(clusters) > 2:
            m = len(clusters)
            r = D.sum(axis=1) / (m - 2)
            best = None
            for i in range(m):
                for j in range(i + 1, m):
                    q = D[i, j] - r[i] - r[j]
                    if best is None or q < best[0]:
                        best = (q, i, j)
            _, i, j = best
            dij = D[i, j]
            di = 0.5 * dij + 0.5 * (r[i] - r[j])
            dj = dij - di
            pointers.append([clusters[i], clusters[j]])
            distances.append([di, dj])
            new_node = n + len(pointers)
            keep = [k for k in range(m) if k not in (i, j)]
            if method == "equivar":
                alpha = 0.5
            else:
                alpha = 0.5 + (r[i] - r[j]) / (2 * dij) \
                    if dij != 0 else 0.5
            newD = np.zeros((len(keep) + 1, len(keep) + 1))
            for x, kx in enumerate(keep):
                for y, ky in enumerate(keep):
                    newD[x, y] = D[kx, ky]
                duk = alpha * D[i, kx] + (1 - alpha) * D[j, kx] \
                    - alpha * di - (1 - alpha) * dj
                newD[x, -1] = newD[-1, x] = duk
            clusters = [clusters[k] for k in keep] + [new_node]
            D = newD
        pointers.append([clusters[0], clusters[1]])
        distances.append([D[0, 1] / 2, D[0, 1] / 2])
        return tree_struct(pointers, distances, names)

    # ---------- multialign ----------
    def b_multialign(it, a):
        name = "multialign"
        need(name, a, 1)
        seqs, heads, kind = seqs_of(name, a[0])
        if len(seqs) < 2:
            err(name, "دست‌کم دو توالی لازم است")
        rest = list(a[1:])
        tree = None
        if rest and isinstance(rest[0], StructArray) \
                and fields_of(rest[0]) is not None \
                and "Pointers" in fields_of(rest[0]):
            tree = rest.pop(0)
        opts = opts_of(name, rest, [
            "ScoringMatrix", "GapOpen", "ExtendGap",
            "ExistingGapAdjust", "TerminalGapAdjust",
            "DelayCutoff", "Alphabet", "UseParallel",
            "Weights"])
        if "ScoringMatrix" in opts and (
                isinstance(opts["ScoringMatrix"], str)
                or text_of(opts["ScoringMatrix"]) is not None):
            err(name, "ماتریس امتیاز نام‌دار پشتیبانی نمی‌شود؛ "
                      "ماتریس عددی بدهید")
        alpha = alphabet_of(name, seqs, opts.get("Alphabet"))
        R = 5 if alpha == "NT" else 21
        if "ScoringMatrix" in opts:
            S = arr(name, opts["ScoringMatrix"], "ScoringMatrix")
            if S.shape != (R - 1, R - 1):
                err(name, "ScoringMatrix اندازهٔ درست ندارد")
        else:
            S = np.full((R - 1, R - 1), -4.0)
            np.fill_diagonal(S, 5.0)
        g1, g2 = gap_pair(name, opts, "GapOpen", 8.0)
        e1, e2 = gap_pair(name, opts, "ExtendGap", None) \
            if "ExtendGap" in opts else (g1, g2)
        existing = truthy(name, opts["ExistingGapAdjust"],
                          "ExistingGapAdjust") \
            if "ExistingGapAdjust" in opts else True
        terminal = truthy(name, opts["TerminalGapAdjust"],
                          "TerminalGapAdjust") \
            if "TerminalGapAdjust" in opts else False
        n = len(seqs)
        if tree is None:
            # pairwise p-distances after NW, NJ guide tree
            score_fn = simple_score(alpha)
            D = np.zeros((n, n))
            for i in range(n):
                for j in range(i + 1, n):
                    _, a1, a2 = nw_align(
                        seqs[i].replace("-", ""),
                        seqs[j].replace("-", ""),
                        score_fn, g1, e1)
                    pairs = [(x, y) for x, y in zip(a1, a2)
                             if x != "-" and y != "-"]
                    p = (sum(1 for x, y in pairs if x != y)
                         / len(pairs)) if pairs else 1.0
                    D[i, j] = D[j, i] = p
            if n == 2:
                pointers = [[1, 2]]
            else:
                guide = b_seqneighjoin(it, [D])
                pointers, _, _, _ = tree_parts(name, guide)
        else:
            pointers, _, _, _ = tree_parts(name, tree)
        # clusters by node id: (leaf indices, aligned seqs)
        clusters = {i + 1: ([i], [seqs[i].replace("-", "")])
                    for i in range(n)}
        for bidx, (c1, c2) in enumerate(pointers):
            if c1 not in clusters or c2 not in clusters:
                err(name, "درخت راهنما با توالی‌ها نمی‌خواند")
            idx1, al1 = clusters.pop(c1)
            idx2, al2 = clusters.pop(c2)
            P = profile_of(al1, alpha)
            Q = profile_of(al2, alpha)
            _, H1, H2, _ = prof_align(name, P, Q, S, g1, g2,
                                      e1, e2, existing,
                                      terminal)
            h1 = [int(x) for x in H1.ravel()]
            h2 = [int(x) for x in H2.ravel()]

            def expand(aligned, h):
                out = []
                for s in aligned:
                    out.append("".join(
                        s[k - 1] if k > 0 else "-"
                        for k in h))
                return out
            clusters[n + bidx + 1] = (
                idx1 + idx2, expand(al1, h1) + expand(al2, h2))
        if len(clusters) != 1:
            err(name, "درخت راهنما کامل نیست")
        idx, aligned = next(iter(clusters.values()))
        out = [""] * n
        for pos, leaf in enumerate(idx):
            out[leaf] = aligned[pos]
        if kind == "struct":
            recs = [{"Header": heads[i], "Sequence": out[i]}
                    for i in range(n)]
            return struct_array(["Header", "Sequence"], recs)
        return cell_of(out)

    # ---------- file helpers ----------
    def read_text(name, path):
        if "://" in path:
            err(name, "URL پشتیبانی نمی‌شود")
        try:
            with open(path, encoding="utf-8",
                      errors="replace") as fh:
                return fh.read()
        except OSError as ex:
            err(name, f"فایل خوانده نشد: {ex.strerror or ex}")

    def write_text(name, path, text, append=False):
        try:
            with open(path, "a" if append else "w",
                      encoding="utf-8") as fh:
                fh.write(text)
        except OSError as ex:
            err(name, f"فایل نوشته نشد: {ex.strerror or ex}")

    def parse_fasta(text):
        recs, head, seq = [], None, []
        for line in text.splitlines():
            line = line.strip()
            if line.startswith(">"):
                if head is not None:
                    recs.append((head, "".join(seq)))
                head, seq = line[1:].strip(), []
            elif line:
                seq.append(line.replace(" ", "").upper())
        if head is not None:
            recs.append((head, "".join(seq)))
        return recs

    def parse_fastq(text):
        lines = [ln.rstrip("\n") for ln in text.splitlines()]
        recs, i = [], 0
        while i < len(lines):
            if not lines[i].strip():
                i += 1
                continue
            if not lines[i].startswith("@") or i + 3 >= len(lines) + 1:
                break
            head = lines[i][1:].strip()
            seq = lines[i + 1].strip().upper()
            qual = lines[i + 3].rstrip()
            recs.append((head, seq, qual))
            i += 4
        return recs

    def block_slice(name, recs, opts):
        if "BlockRead" not in opts:
            return recs
        v = arr(name, opts["BlockRead"], "BlockRead").ravel()
        if v.size == 1:
            lo = hi = int(v[0])
        elif v.size == 2:
            lo = int(v[0])
            hi = len(recs) if math.isinf(v[1]) else int(v[1])
        else:
            err(name, "BlockRead اسکالر یا بردار دوتایی باشد")
        return recs[max(0, lo - 1):hi]

    def maybe_trim(head, opts, name):
        if "TrimHeaders" in opts and truthy(
                name, opts["TrimHeaders"], "TrimHeaders"):
            return head.split()[0] if head.split() else head
        return head

    def b_fastaread(it, a):
        name = "fastaread"
        need(name, a, 1)
        path = text_arg(name, a[0], "File")
        opts = opts_of(name, a[1:], ["TrimHeaders",
                                     "BlockRead"])
        recs = block_slice(name, parse_fasta(
            read_text(name, path)), opts)
        heads = [maybe_trim(h, opts, name) for h, _ in recs]
        seqs = [s for _, s in recs]
        st = struct_array(["Header", "Sequence"],
                          [{"Header": h, "Sequence": s}
                           for h, s in zip(heads, seqs)])
        return multi_out(it, [st, cell_of(heads),
                              cell_of(seqs)])

    def records_of(name, v, with_qual=False):
        if isinstance(v, StructArray):
            recs = []
            for r in v.data:
                for rec in r:
                    recs.append((str(rec.get("Header", "")),
                                 seq_of(name, rec["Sequence"]),
                                 str(rec.get("Quality", ""))))
            return recs
        err(name, "ساختار Header و Sequence لازم است")

    def b_fastawrite(it, a):
        name = "fastawrite"
        need(name, a, 2, 4)
        path = text_arg(name, a[0], "File")
        rest = list(a[1:])
        append = False
        # trailing name-value Append
        if len(rest) >= 2 and text_of(rest[-2]) is not None \
                and str(text_of(rest[-2])).lower() == "append":
            append = truthy(name, rest[-1], "Append")
            rest = rest[:-2]
        if len(rest) == 1:
            recs = records_of(name, rest[0])
        elif len(rest) == 2:
            heads = names_of(name, rest[0],
                             len(seqs_of(name, rest[1])[0])) \
                if cell_items(rest[0]) is not None else \
                [text_arg(name, rest[0], "Header")]
            seqs = seqs_of(name, rest[1])[0]
            if len(heads) != len(seqs):
                err(name, "شمار سربرگ و توالی برابر باشد")
            recs = [(h, s, "") for h, s in zip(heads, seqs)]
        else:
            err(name, "fastawrite(File,Header,Sequence) یا "
                      "fastawrite(File,Struct)")
        lines = []
        for h, s, _ in recs:
            lines.append(f">{h}")
            for k in range(0, max(len(s), 1), 60):
                lines.append(s[k:k + 60])
        write_text(name, path, "\n".join(lines) + "\n", append)
        return np.array([[float(len(recs))]])

    def file_info(name, path, n_entries):
        try:
            st = os.stat(path)
        except OSError as ex:
            err(name, f"فایل یافت نشد: {ex.strerror or ex}")
        import datetime
        mod = datetime.datetime.fromtimestamp(
            st.st_mtime).strftime("%d-%b-%Y %H:%M:%S")
        return struct_of([
            ("Filename", path),
            ("FileSize", np.array([[float(st.st_size)]])),
            ("FileModDate", mod),
            ("NumEntries", np.array([[float(n_entries)]])),
        ])

    def b_fastainfo(it, a):
        name = "fastainfo"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "File")
        recs = parse_fasta(read_text(name, path))
        return file_info(name, path, len(recs))

    def b_fastqread(it, a):
        name = "fastqread"
        need(name, a, 1)
        path = text_arg(name, a[0], "File")
        opts = opts_of(name, a[1:], ["TrimHeaders",
                                     "BlockRead",
                                     "HeaderOnly"])
        recs = block_slice(name, parse_fastq(
            read_text(name, path)), opts)
        heads = [maybe_trim(h, opts, name) for h, _, _ in recs]
        seqs = [s for _, s, _ in recs]
        quals = [q for _, _, q in recs]
        if "HeaderOnly" in opts and truthy(
                name, opts["HeaderOnly"], "HeaderOnly"):
            st = struct_array(["Header"],
                              [{"Header": h} for h in heads])
        else:
            st = struct_array(
                ["Header", "Sequence", "Quality"],
                [{"Header": h, "Sequence": s, "Quality": q}
                 for h, s, q in zip(heads, seqs, quals)])
        return multi_out(it, [st, cell_of(heads),
                              cell_of(seqs), cell_of(quals)])

    def b_fastqwrite(it, a):
        name = "fastqwrite"
        need(name, a, 2, 5)
        path = text_arg(name, a[0], "File")
        rest = list(a[1:])
        append = False
        if len(rest) >= 2 and text_of(rest[-2]) is not None \
                and str(text_of(rest[-2])).lower() == "append":
            append = truthy(name, rest[-1], "Append")
            rest = rest[:-2]
        if len(rest) == 1:
            recs = records_of(name, rest[0], True)
        elif len(rest) == 3:
            seqs = seqs_of(name, rest[1])[0]
            heads = names_of(name, rest[0], len(seqs)) \
                if cell_items(rest[0]) is not None else \
                [text_arg(name, rest[0], "Header")]
            qitems = cell_items(rest[2])
            quals = [text_arg(name, q, "Quality")
                     for q in qitems] if qitems is not None \
                else [text_arg(name, rest[2], "Quality")]
            if not (len(heads) == len(seqs) == len(quals)):
                err(name, "شمار سربرگ و توالی و کیفیت برابر باشد")
            recs = list(zip(heads, seqs, quals))
        else:
            err(name, "fastqwrite(File,Struct) یا "
                      "fastqwrite(File,Header,Sequence,Quality)")
        lines = []
        for h, s, q in recs:
            if len(q) != len(s):
                err(name, "طول کیفیت با توالی برابر باشد")
            lines += [f"@{h}", s, "+", q]
        write_text(name, path, "\n".join(lines) + "\n", append)
        return np.array([[float(len(recs))]])

    def b_fastqinfo(it, a):
        name = "fastqinfo"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "File")
        recs = parse_fastq(read_text(name, path))
        return file_info(name, path, len(recs))

    def b_multialignread(it, a):
        name = "multialignread"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "File")
        text = read_text(name, path)
        recs = {}
        order = []
        if text.lstrip().startswith(">"):
            for h, s in parse_fasta(text):
                recs[h] = s; order.append(h)
        else:
            in_msf = False
            for line in text.splitlines():
                if line.strip() == "//":
                    in_msf = True
                    continue
                parts = line.split()
                if len(parts) < 2:
                    continue
                head = parts[0]
                if head.upper() in ("CLUSTAL", "MSF:", "NAME:",
                                    "CHECK:", "WEIGHT:"):
                    continue
                seq = "".join(parts[1:])
                if not re.fullmatch(r"[A-Za-z\-\.\*]+", seq):
                    continue
                seq = seq.replace(".", "-").upper()
                if head not in recs:
                    recs[head] = ""; order.append(head)
                recs[head] += seq
        if not order:
            err(name, "هم‌ترازی خوانده نشد")
        return struct_array(
            ["Header", "Sequence"],
            [{"Header": h, "Sequence": recs[h]}
             for h in order])

    # ---------- Newick ----------
    def parse_newick(name, text):
        s = text.strip()
        pos = [0]

        def peek():
            return s[pos[0]] if pos[0] < len(s) else ""

        def parse_node():
            if peek() == "(":
                pos[0] += 1
                children = []
                while True:
                    children.append(parse_node())
                    if peek() == ",":
                        pos[0] += 1
                        continue
                    break
                if peek() != ")":
                    err(name, "Newick نادرست است")
                pos[0] += 1
                node = {"children": children}
            else:
                node = {"children": []}
            # label
            start = pos[0]
            if peek() == "'":
                pos[0] += 1
                start = pos[0]
                while peek() and peek() != "'":
                    pos[0] += 1
                label = s[start:pos[0]]
                pos[0] += 1
            else:
                while peek() and peek() not in ":,();[]":
                    pos[0] += 1
                label = s[start:pos[0]].strip()
            node["label"] = label
            node["length"] = None
            node["boot"] = None
            if peek() == ":":
                pos[0] += 1
                start = pos[0]
                while peek() and peek() not in ",();[]":
                    pos[0] += 1
                try:
                    node["length"] = float(s[start:pos[0]])
                except ValueError:
                    err(name, "طول شاخهٔ Newick نادرست است")
            if peek() == "[":
                end = s.find("]", pos[0])
                if end < 0:
                    err(name, "Newick نادرست است")
                try:
                    node["boot"] = float(s[pos[0] + 1:end])
                except ValueError:
                    pass
                pos[0] = end + 1
            if node["boot"] is None and node["children"] \
                    and label:
                try:
                    node["boot"] = float(label)
                    node["label"] = ""
                except ValueError:
                    pass
            return node
        root = parse_node()
        return root

    def tree_from_nested(root):
        leaves = []

        def collect(node):
            if not node["children"]:
                node["leaf"] = len(leaves) + 1
                leaves.append(node["label"]
                              or f"Leaf{len(leaves) + 1}")
            else:
                for c in node["children"]:
                    collect(c)
        collect(root)
        n = len(leaves)
        pointers, distances, branch_names, boots = [], [], [], []

        def build(node):
            # returns node id; binarize polytomy with 0 lengths
            if not node["children"]:
                return node["leaf"]
            child_ids = []
            for c in node["children"]:
                cid = build(c)
                child_ids.append(
                    (cid, 0.0 if c["length"] is None
                     else c["length"]))
            while len(child_ids) > 2:
                (c1, l1), (c2, l2) = child_ids[0], child_ids[1]
                pointers.append([c1, c2])
                distances.append([l1, l2])
                branch_names.append("")
                boots.append(float("nan"))
                child_ids = [(n + len(pointers), 0.0)] \
                    + child_ids[2:]
            pointers.append([child_ids[0][0], child_ids[1][0]])
            distances.append([child_ids[0][1], child_ids[1][1]])
            branch_names.append(node["label"] or "")
            boots.append(node["boot"] if node["boot"]
                         is not None else float("nan"))
            return n + len(pointers)
        build(root)
        return pointers, distances, leaves, branch_names, boots

    def b_phytreeread(it, a):
        name = "phytreeread"
        need(name, a, 1, 1)
        path = text_arg(name, a[0], "File")
        text = read_text(name, path)
        if "#NEXUS" in text.upper():
            m = re.search(r"tree[^=]*=\s*(\(.+?;)\s*$",
                          text, re.I | re.S | re.M)
            if not m:
                err(name, "درخت Nexus یافت نشد")
            text = m.group(1)
        root = parse_newick(name, text)
        pointers, distances, leaves, bnames, boots = \
            tree_from_nested(root)
        tree = tree_struct(pointers, distances, leaves, bnames)
        boot = np.asarray(boots, dtype=float).reshape(-1, 1)
        return multi_out(it, [tree, boot])

    def b_phytreewrite(it, a):
        name = "phytreewrite"
        need(name, a, 1)
        if len(a) == 1 or fields_of(a[0]) is not None:
            tree = a[0]
            path = None
            rest = list(a[1:])
        else:
            path = text_arg(name, a[0], "File")
            tree = a[1]
            rest = list(a[2:])
        opts = opts_of(name, rest, ["Distances",
                                    "BranchNames"])
        pointers, distances, leaves, bnames = \
            tree_parts(name, tree)
        if "Distances" in opts and not truthy(
                name, opts["Distances"], "Distances"):
            distances = [[0.0, 0.0]] * len(distances)
            # strip lengths by rendering manually
            n = len(leaves)

            def render(node):
                if node <= n:
                    return leaves[node - 1]
                b = node - n - 1
                return "(" + ",".join(
                    render(int(pointers[b][k]))
                    for k in range(2)) + ")"
            text = render(n + len(pointers)) + ";\n"
        else:
            use_names = bnames
            if "BranchNames" in opts and not truthy(
                    name, opts["BranchNames"], "BranchNames"):
                use_names = [""] * len(bnames)
            text = newick_of(pointers, distances, leaves,
                             use_names) + "\n"
        if path is not None:
            write_text(name, path, text)
        return text.strip()

    # ---------- HMM ----------
    def b_hmmestimate(it, a):
        name = "hmmestimate"
        need(name, a, 2)
        seq = arr(name, a[0], "seq").ravel()
        states = arr(name, a[1], "states").ravel()
        opts = opts_of(name, a[2:], ["Symbols", "Statenames",
                                     "Pseudocounts"])
        if len(seq) != len(states) or len(seq) == 0:
            err(name, "seq و states هم‌طول باشند")
        if np.any(seq != np.round(seq)) or np.any(seq < 1) \
                or np.any(states != np.round(states)) \
                or np.any(states < 1):
            err(name, "seq و states صحیح مثبت باشند")
        n_states = int(states.max())
        n_sym = int(seq.max())
        if "Statenames" in opts:
            items = cell_items(opts["Statenames"])
            if items is not None:
                n_states = max(n_states, len(items))
        if "Symbols" in opts:
            items = cell_items(opts["Symbols"])
            if items is not None:
                n_sym = max(n_sym, len(items))
            elif isinstance(opts["Symbols"], str):
                n_sym = max(n_sym, len(opts["Symbols"]))
        pseudo = scalar(name, opts["Pseudocounts"],
                        "Pseudocounts") \
            if "Pseudocounts" in opts else 0.0
        trans = np.full((n_states, n_states), pseudo)
        emis = np.full((n_states, n_sym), pseudo)
        for k in range(len(seq)):
            emis[int(states[k]) - 1, int(seq[k]) - 1] += 1
            if k + 1 < len(seq):
                trans[int(states[k]) - 1,
                      int(states[k + 1]) - 1] += 1
        def norm(M):
            s = M.sum(axis=1, keepdims=True)
            return np.where(s > 0, M / np.maximum(s, 1e-300),
                            0.0)
        return multi_out(it, [norm(trans), norm(emis)])

    def b_hmmgenerate(it, a):
        name = "hmmgenerate"
        need(name, a, 3)
        length = int(scalar(name, a[0], "len"))
        trans = arr(name, a[1], "trans")
        emis = arr(name, a[2], "emis")
        opts = opts_of(name, a[3:], ["Symbols", "Statenames"])
        if length < 0 or trans.shape[0] != trans.shape[1] \
                or emis.shape[0] != trans.shape[0]:
            err(name, "ابعاد trans و emis نادرست است")
        for M, what in ((trans, "trans"), (emis, "emis")):
            if np.any(M < 0) or np.any(
                    np.abs(M.sum(axis=1) - 1) > 1e-6):
                err(name, f"سطرهای {what} احتمال باشند")

        def draw(probs):
            u = random.random()
            c = 0.0
            for idx, p in enumerate(probs):
                c += p
                if u < c:
                    return idx
            return len(probs) - 1
        state = 0  # state 1 at step 0
        seq, states = [], []
        for _ in range(length):
            state = draw(trans[state])
            states.append(state + 1)
            seq.append(draw(emis[state]) + 1)
        seq_out = row(seq)
        states_out = row(states)
        if "Symbols" in opts:
            items = cell_items(opts["Symbols"])
            if items is not None:
                seq_out = cell_of([items[s - 1] for s in seq])
            elif isinstance(opts["Symbols"], str):
                sym = opts["Symbols"]
                seq_out = "".join(sym[s - 1] for s in seq)
        if "Statenames" in opts:
            items = cell_items(opts["Statenames"])
            if items is not None:
                states_out = cell_of(
                    [items[s - 1] for s in states])
        return multi_out(it, [seq_out, states_out])

    # ---------- dnds ----------
    def codon_sites(codon):
        """Synonymous sites S for a codon (Nei-Gojobori)."""
        aa = CODON_AA[codon]
        s = 0.0
        for pos in range(3):
            syn = 0
            for base in NT4:
                if base == codon[pos]:
                    continue
                mut = codon[:pos] + base + codon[pos + 1:]
                if CODON_AA[mut] == aa:
                    syn += 1
            s += syn / 3
        return s

    def codon_diffs(c1, c2):
        """(Sd, Nd) averaged over mutational paths."""
        diffs = [i for i in range(3) if c1[i] != c2[i]]
        if not diffs:
            return 0.0, 0.0
        import itertools
        sd = nd = 0.0
        paths = list(itertools.permutations(diffs))
        for path in paths:
            cur = list(c1)
            for pos in path:
                before = CODON_AA["".join(cur)]
                cur[pos] = c2[pos]
                after = CODON_AA["".join(cur)]
                if before == after:
                    sd += 1
                else:
                    nd += 1
        return sd / len(paths), nd / len(paths)

    def b_dnds(it, a):
        name = "dnds"
        need(name, a, 2)
        s1 = seq_of(name, a[0], "SeqNT1").replace("U", "T")
        s2 = seq_of(name, a[1], "SeqNT2").replace("U", "T")
        opts = opts_of(name, a[2:], ["GeneticCode", "Verbose"])
        if "GeneticCode" in opts:
            code = opts["GeneticCode"]
            if isinstance(code, str) or text_of(code) is not None:
                if text_arg(name, code, "GeneticCode") \
                        not in ("Standard", "1"):
                    err(name, "فقط کد ژنتیکی استاندارد "
                              "پشتیبانی می‌شود")
            elif scalar(name, code, "GeneticCode") != 1:
                err(name, "فقط کد ژنتیکی استاندارد "
                          "پشتیبانی می‌شود")
        if len(s1) != len(s2) or len(s1) % 3 != 0:
            err(name, "توالی‌ها هم‌طول و مضرب سه باشند")
        S = N = Sd = Nd = 0.0
        for k in range(0, len(s1), 3):
            c1, c2 = s1[k:k + 3], s2[k:k + 3]
            if any(c not in NT4 for c in c1 + c2):
                continue
            if CODON_AA[c1] == "*" or CODON_AA[c2] == "*":
                continue
            s_sites = (codon_sites(c1) + codon_sites(c2)) / 2
            S += s_sites
            N += 3 - s_sites
            sd, nd = codon_diffs(c1, c2)
            Sd += sd; Nd += nd
        eps = 2.220446049250313e-16

        def jc(p):
            if p >= 0.75:
                return float("nan")
            return -0.75 * math.log(max(eps, 1 - 4 * p / 3))
        ds = jc(Sd / S) if S > 0 else float("nan")
        dn = jc(Nd / N) if N > 0 else float("nan")
        return multi_out(it, [np.array([[dn]]),
                              np.array([[ds]])])

    # ---------- PDB ----------
    def parse_pdb(name, text, model_num=1):
        header = title = compound = source = ""
        keywords = authors = ""
        seqres = {}   # chain -> [resnames]
        seqres_num = {}
        atoms, hetatoms, helix, sheet, conect = [], [], [], [], []
        model = 0
        seen_model = False
        for line in text.splitlines():
            rec = line[:6].strip()
            if rec == "MODEL":
                model += 1
                seen_model = True
                continue
            if rec == "ENDMDL":
                if seen_model and model >= model_num:
                    break
                continue
            cur_model = model if seen_model else 1
            if rec == "HEADER":
                header = line[10:].strip()
            elif rec == "TITLE":
                title = (title + " " + line[10:].strip()).strip()
            elif rec == "COMPND":
                compound = (compound + " "
                            + line[10:].strip()).strip()
            elif rec == "SOURCE":
                source = (source + " "
                          + line[10:].strip()).strip()
            elif rec == "KEYWDS":
                keywords = (keywords + " "
                            + line[10:].strip()).strip()
            elif rec == "AUTHOR":
                authors = (authors + " "
                           + line[10:].strip()).strip()
            elif rec == "SEQRES":
                chain = line[11] if len(line) > 11 else ""
                try:
                    num = int(line[13:17])
                except ValueError:
                    num = 0
                seqres_num[chain] = num
                seqres.setdefault(chain, []).extend(
                    line[19:].split())
            elif rec in ("ATOM", "HETATM"):
                if cur_model != model_num:
                    continue
                def fld(lo, hi, default=""):
                    return line[lo:hi].strip() \
                        if len(line) > lo else default
                def num(lo, hi, default=0.0):
                    try:
                        return float(line[lo:hi])
                    except (ValueError, IndexError):
                        return default
                atom = {
                    "AtomSerNo": np.array([[num(6, 11)]]),
                    "AtomName": fld(12, 16),
                    "altLoc": fld(16, 17),
                    "resName": fld(17, 20),
                    "chainID": fld(21, 22),
                    "resSeq": np.array([[num(22, 26)]]),
                    "iCode": fld(26, 27),
                    "X": np.array([[num(30, 38)]]),
                    "Y": np.array([[num(38, 46)]]),
                    "Z": np.array([[num(46, 54)]]),
                    "occupancy": np.array([[num(54, 60, 1.0)]]),
                    "tempFactor": np.array([[num(60, 66)]]),
                    "element": fld(76, 78),
                }
                (atoms if rec == "ATOM" else hetatoms).append(atom)
            elif rec == "HELIX":
                helix.append(line.strip())
            elif rec == "SHEET":
                sheet.append(line.strip())
            elif rec == "CONECT":
                conect.append([int(x) for x in line[6:].split()
                               if x.isdigit()])
        atom_fields = ["AtomSerNo", "AtomName", "altLoc",
                       "resName", "chainID", "resSeq", "iCode",
                       "X", "Y", "Z", "occupancy", "tempFactor",
                       "element"]
        seq_struct = struct_of([
            ("NumOfResidues", row(
                [seqres_num.get(c, len(seqres[c]))
                 for c in seqres])),
            ("ChainID", cell_of(list(seqres.keys()))),
            ("ResidueNames", cell_of(
                [cell_of(seqres[c]) for c in seqres])),
        ])
        model_struct = struct_of([
            ("Atom", struct_array(atom_fields, atoms)),
            ("HeterogenAtom", struct_array(atom_fields,
                                           hetatoms)),
        ])
        return struct_of([
            ("Header", header), ("Title", title),
            ("Compound", compound), ("Source", source),
            ("Keywords", keywords), ("Authors", authors),
            ("Sequence", seq_struct),
            ("Helix", cell_of(helix)),
            ("Sheet", cell_of(sheet)),
            ("Model", model_struct),
            ("Connectivity", cell_of(
                [row(c) for c in conect])),
        ])

    def pdb_atoms(name, v):
        f = fields_of(v)
        if f is None or "Model" not in f:
            err(name, "ساختار PDB با میدان Model لازم است")
        mf = fields_of(f["Model"])
        atoms = []
        for key in ("Atom", "HeterogenAtom"):
            sa = mf.get(key)
            if isinstance(sa, StructArray):
                for r in sa.data:
                    for rec in r:
                        atoms.append((key, rec))
        return f, mf, atoms

    def atom_xyz(rec):
        return np.array([float(np.asarray(rec[k]).ravel()[0])
                         for k in ("X", "Y", "Z")])

    def b_pdbread(it, a):
        name = "pdbread"
        need(name, a, 1)
        path = text_arg(name, a[0], "File")
        opts = opts_of(name, a[1:], ["ModelNum"])
        model_num = int(scalar(name, opts["ModelNum"],
                               "ModelNum")) \
            if "ModelNum" in opts else 1
        return parse_pdb(name, read_text(name, path), model_num)

    def pdb_lines(name, v):
        f, mf, atoms = pdb_atoms(name, v)
        lines = []
        if f.get("Header"):
            lines.append(f"HEADER    {f['Header']}")
        if f.get("Title"):
            lines.append(f"TITLE     {f['Title']}")
        seqf = fields_of(f.get("Sequence")) \
            if isinstance(f.get("Sequence"), StructArray) \
            else None
        if seqf is not None:
            chains = cell_items(seqf.get("ChainID")) or []
            res_cells = cell_items(seqf.get("ResidueNames")) \
                or []
            for chain, cell in zip(chains, res_cells):
                residues = cell_items(cell) or []
                for start in range(0, len(residues), 13):
                    chunk = residues[start:start + 13]
                    lines.append(
                        f"SEQRES {start // 13 + 1:3d} {chain} "
                        f"{len(residues):4d}  "
                        + " ".join(f"{r:>3s}" for r in chunk))
        for key, rec in atoms:
            rec_name = "ATOM  " if key == "Atom" else "HETATM"
            xyz = atom_xyz(rec)
            lines.append(
                f"{rec_name}{int(float(np.asarray(rec['AtomSerNo']).ravel()[0])):5d} "
                f"{str(rec.get('AtomName', '')):^4s}"
                f"{str(rec.get('altLoc', '')):1s}"
                f"{str(rec.get('resName', '')):>3s} "
                f"{str(rec.get('chainID', '')):1s}"
                f"{int(float(np.asarray(rec['resSeq']).ravel()[0])):4d}"
                f"{str(rec.get('iCode', '')):1s}   "
                f"{xyz[0]:8.3f}{xyz[1]:8.3f}{xyz[2]:8.3f}"
                f"{float(np.asarray(rec.get('occupancy', 1)).ravel()[0]):6.2f}"
                f"{float(np.asarray(rec.get('tempFactor', 0)).ravel()[0]):6.2f}"
                f"          {str(rec.get('element', '')):>2s}")
        lines.append("END")
        return lines

    def b_pdbwrite(it, a):
        name = "pdbwrite"
        need(name, a, 2, 2)
        path = text_arg(name, a[0], "File")
        lines = pdb_lines(name, a[1])
        if path:
            write_text(name, path, "\n".join(lines) + "\n")
        return cell_col(lines)

    def dihedral(p1, p2, p3, p4):
        b1 = p2 - p1
        b2 = p3 - p2
        b3 = p4 - p3
        n1 = np.cross(b1, b2)
        n2 = np.cross(b2, b3)
        if np.linalg.norm(n1) == 0 or np.linalg.norm(n2) == 0:
            return float("nan")
        n1 = n1 / np.linalg.norm(n1)
        n2 = n2 / np.linalg.norm(n2)
        m = np.cross(n1, b2 / np.linalg.norm(b2))
        return math.degrees(math.atan2(np.dot(m, n2),
                                       np.dot(n1, n2)))

    def b_ramachandran(it, a):
        name = "ramachandran"
        need(name, a, 1)
        opts = opts_of(name, a[1:], ["Chain", "Plot", "Model",
                                     "Glycine", "Regions",
                                     "RegionDef"])
        if isinstance(a[0], StructArray):
            pdb = a[0]
        else:
            path = text_arg(name, a[0], "File")
            if not os.path.exists(path):
                err(name, "شناسهٔ PDB برخط پشتیبانی نمی‌شود؛ "
                          "فایل یا ساختار بدهید")
            model_num = int(scalar(name, opts["Model"],
                                   "Model")) \
                if "Model" in opts else 1
            pdb = parse_pdb(name, read_text(name, path),
                            model_num)
        _, _, atoms = pdb_atoms(name, pdb)
        chains_wanted = None
        if "Chain" in opts:
            v = opts["Chain"]
            items = cell_items(v)
            if items is not None:
                chains_wanted = [str(x) for x in items]
            else:
                t = text_arg(name, v, "Chain")
                chains_wanted = None if t.lower() == "all" \
                    else [t]
        residues = {}
        order = []
        for key, rec in atoms:
            if key != "Atom":
                continue
            chain = str(rec.get("chainID", ""))
            if chains_wanted is not None \
                    and chain not in chains_wanted:
                continue
            rkey = (chain, int(float(np.asarray(
                rec["resSeq"]).ravel()[0])))
            if rkey not in residues:
                residues[rkey] = {"resName": rec.get("resName"),
                                  "atoms": {}}
                order.append(rkey)
            residues[rkey]["atoms"][str(
                rec.get("AtomName", "")).strip()] = \
                atom_xyz(rec)
        chains, nums, names, phi, psi, omega = [], [], [], [], [], []
        by_chain = {}
        for rkey in order:
            by_chain.setdefault(rkey[0], []).append(rkey)
        for chain, keys in by_chain.items():
            keys = sorted(keys, key=lambda k: k[1])
            for idx, rkey in enumerate(keys):
                at = residues[rkey]["atoms"]
                if not all(k in at for k in ("N", "CA", "C")):
                    continue
                prev = residues[keys[idx - 1]]["atoms"] \
                    if idx > 0 else None
                nxt = residues[keys[idx + 1]]["atoms"] \
                    if idx + 1 < len(keys) else None
                chains.append(chain)
                nums.append(rkey[1])
                names.append(str(residues[rkey]["resName"]))
                phi.append(dihedral(prev["C"], at["N"],
                                    at["CA"], at["C"])
                           if prev and "C" in prev
                           else float("nan"))
                psi.append(dihedral(at["N"], at["CA"], at["C"],
                                    nxt["N"])
                           if nxt and "N" in nxt
                           else float("nan"))
                omega.append(dihedral(prev["CA"], prev["C"],
                                      at["N"], at["CA"])
                             if prev and "CA" in prev
                             and "C" in prev
                             else float("nan"))
        return struct_of([
            ("Chain", cell_col(chains)),
            ("ResidueNum", np.asarray(nums, dtype=float)
             .reshape(-1, 1)),
            ("ResidueName", cell_col(names)),
            ("Phi", np.asarray(phi).reshape(-1, 1)),
            ("Psi", np.asarray(psi).reshape(-1, 1)),
            ("Omega", np.asarray(omega).reshape(-1, 1)),
        ])

    def transform_pdb(name, v, R, t):
        f, mf, atoms = pdb_atoms(name, v)
        atom_fields = ["AtomSerNo", "AtomName", "altLoc",
                       "resName", "chainID", "resSeq", "iCode",
                       "X", "Y", "Z", "occupancy", "tempFactor",
                       "element"]
        new = {"Atom": [], "HeterogenAtom": []}
        for key, rec in atoms:
            xyz = R @ atom_xyz(rec) + t
            rec2 = dict(rec)
            rec2["X"] = np.array([[xyz[0]]])
            rec2["Y"] = np.array([[xyz[1]]])
            rec2["Z"] = np.array([[xyz[2]]])
            new[key].append(rec2)
        pairs = []
        for k, val in f.items():
            if k == "Model":
                pairs.append(("Model", struct_of([
                    ("Atom", struct_array(atom_fields,
                                          new["Atom"])),
                    ("HeterogenAtom", struct_array(
                        atom_fields, new["HeterogenAtom"])),
                ])))
            else:
                pairs.append((k, val))
        return struct_of(pairs)

    def b_pdbtransform(it, a):
        name = "pdbtransform"
        need(name, a, 1)
        opts = opts_of(name, a[1:], ["Translation", "Rotation",
                                     "Scale", "Transform"])
        R = np.eye(3)
        t = np.zeros(3)
        if "Transform" in opts:
            T = arr(name, opts["Transform"], "Transform")
            if T.shape == (4, 4):
                R, t = T[:3, :3], T[:3, 3]
            elif T.shape == (3, 4):
                R, t = T[:, :3], T[:, 3]
            else:
                err(name, "Transform ماتریس 4x4 یا 3x4 باشد")
        if "Rotation" in opts:
            Rm = arr(name, opts["Rotation"], "Rotation")
            if Rm.shape != (3, 3):
                err(name, "Rotation ماتریس 3x3 باشد")
            R = Rm @ R
        if "Scale" in opts:
            s = arr(name, opts["Scale"], "Scale").ravel()
            if s.size == 1:
                R = s[0] * R
            elif s.size == 3:
                R = np.diag(s) @ R
            else:
                err(name, "Scale اسکالر یا بردار سه‌تایی باشد")
        if "Translation" in opts:
            tv = arr(name, opts["Translation"],
                     "Translation").ravel()
            if tv.size != 3:
                err(name, "Translation بردار سه‌تایی باشد")
            t = t + tv
        return transform_pdb(name, a[0], R, t)

    def b_pdbsuperpose(it, a):
        name = "pdbsuperpose"
        need(name, a, 2, 2)
        _, _, atoms1 = pdb_atoms(name, a[0])
        _, _, atoms2 = pdb_atoms(name, a[1])

        def ca_map(atoms):
            out = {}
            for key, rec in atoms:
                if key == "Atom" and str(rec.get(
                        "AtomName", "")).strip() == "CA":
                    out[(str(rec.get("chainID", "")),
                         int(float(np.asarray(
                             rec["resSeq"]).ravel()[0])))] = \
                        atom_xyz(rec)
            return out
        m1, m2 = ca_map(atoms1), ca_map(atoms2)
        common = sorted(set(m1) & set(m2))
        if len(common) < 3:
            err(name, "دست‌کم سه اتم CA مشترک لازم است")
        P = np.array([m2[k] for k in common])  # moving
        Q = np.array([m1[k] for k in common])  # target
        pc, qc = P.mean(axis=0), Q.mean(axis=0)
        Hm = (P - pc).T @ (Q - qc)
        U, _, Vt = np.linalg.svd(Hm)
        d = np.sign(np.linalg.det(Vt.T @ U.T))
        D = np.diag([1, 1, d])
        R = Vt.T @ D @ U.T
        t = qc - R @ pc
        moved = (R @ P.T).T + t
        rmsd = float(np.sqrt(np.mean(
            np.sum((moved - Q) ** 2, axis=1))))
        T = np.eye(4)
        T[:3, :3] = R
        T[:3, 3] = t
        return multi_out(it, [
            transform_pdb(name, a[1], R, t),
            np.array([[rmsd]]), T])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("seqpdist", b_seqpdist,
        "D = seqpdist(Seqs,Name,Value)\n"
        "فاصلهٔ زیستی زوجی توالی‌ها؛ روش پیش‌فرض Jukes-Cantor.\n"
        "مثال: d=seqpdist({'ACGT','ACCT'},'Method',"
        "'p-distance'); s=d(1)")
    reg("seqdotplot", b_seqdotplot,
        "[Matches,Matrix] = seqdotplot(Seq1,Seq2,Window,Number)\n"
        "نمودار نقطه‌ای دو توالی؛ ماتریس تنک تطابق‌ها.\n"
        "مثال: [m,M]=seqdotplot('ACGT','ACGT'); s=m", (-1, 2))
    reg("multialign", b_multialign,
        "SeqsAligned = multialign(Seqs[,Tree])\n"
        "هم‌ترازی چندگانهٔ پیش‌رونده با درخت راهنمای NJ.\n"
        "مثال: ma=multialign({'ACGT','AGT','ACCT'}); "
        "s=numel(ma{1})")
    reg("profalign", b_profalign,
        "[Prof,H1,H2] = profalign(Prof1,Prof2)\n"
        "هم‌ترازی سراسری دو پروفایل با Needleman-Wunsch.\n"
        "مثال: p=seqprofile({'ACGT','ACCT'}); "
        "q=profalign(p,p); s=size(q,2)", (-1, 3))
    reg("seqinsertgaps", b_seqinsertgaps,
        "SeqNTAligned = seqinsertgaps(SeqNT,SeqAAAligned)\n"
        "نشاندن شکاف‌های هم‌ترازی آمینواسید در توالی نوکلئوتید.\n"
        "مثال: s=seqinsertgaps('ATGTTT','M-F'); s=numel(s)")
    reg("fastaread", b_fastaread,
        "[Header,Sequence] = fastaread(File)\n"
        "خواندن فایل FASTA در ساختار Header و Sequence.\n"
        "مثال: p=[tempname '.fa']; fastawrite(p,'a','ACGT'); "
        "r=fastaread(p); s=numel(r(1).Sequence)", (-1, 3))
    reg("fastawrite", b_fastawrite,
        "fastawrite(File,Header,Sequence)\n"
        "نوشتن توالی‌ها در قالب FASTA.\n"
        "مثال: p=[tempname '.fa']; s=fastawrite(p,'a','ACGT')")
    reg("fastainfo", b_fastainfo,
        "Info = fastainfo(File)\n"
        "اطلاعات فایل FASTA و شمار ورودی‌ها.\n"
        "مثال: p=[tempname '.fa']; fastawrite(p,'a','ACGT'); "
        "i=fastainfo(p); s=i.NumEntries")
    reg("fastqread", b_fastqread,
        "FASTQStruct = fastqread(File)\n"
        "خواندن فایل FASTQ؛ Header و Sequence و Quality.\n"
        "مثال: p=[tempname '.fq']; "
        "fastqwrite(p,'a','ACGT','IIII'); r=fastqread(p); "
        "s=numel(r(1).Quality)", (-1, 4))
    reg("fastqwrite", b_fastqwrite,
        "fastqwrite(File,Header,Sequence,Quality)\n"
        "نوشتن توالی‌ها در قالب FASTQ.\n"
        "مثال: p=[tempname '.fq']; "
        "s=fastqwrite(p,'a','ACGT','IIII')")
    reg("fastqinfo", b_fastqinfo,
        "Info = fastqinfo(File)\n"
        "اطلاعات فایل FASTQ و شمار ورودی‌ها.\n"
        "مثال: p=[tempname '.fq']; "
        "fastqwrite(p,'a','ACGT','IIII'); i=fastqinfo(p); "
        "s=i.NumEntries")
    reg("multialignread", b_multialignread,
        "Seqs = multialignread(File)\n"
        "خواندن هم‌ترازی چندگانهٔ ClustalW یا GCG.\n"
        "مثال: p=[tempname '.aln']; fid=fopen(p,'w'); "
        "fprintf(fid,'CLUSTAL\\n\\na ACGT\\nb AC-T\\n'); "
        "fclose(fid); r=multialignread(p); s=numel(r)")
    reg("phytreeread", b_phytreeread,
        "[Tree,Boot] = phytreeread(File)\n"
        "خواندن درخت فیلوژنی Newick یا Nexus.\n"
        "مثال: p=[tempname '.tree']; fid=fopen(p,'w'); "
        "fprintf(fid,'(A:0.1,B:0.2);'); fclose(fid); "
        "t=phytreeread(p); s=t.NumLeaves", (-1, 2))
    reg("phytreewrite", b_phytreewrite,
        "phytreewrite(File,Tree)\n"
        "نوشتن درخت فیلوژنی در قالب Newick.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4]); "
        "s=numel(phytreewrite(t))")
    reg("phytree", b_phytree,
        "Tree = phytree(Pointers,Distances,Names)\n"
        "ساخت درخت فیلوژنی از اشاره‌گر شاخه‌ها و فاصله‌ها.\n"
        "مثال: t=phytree([1 2],[0.1 0.2],{'A','B'}); "
        "s=t.NumLeaves")
    reg("seqlinkage", b_seqlinkage,
        "PhyloTree = seqlinkage(Distances,Method,Names)\n"
        "درخت فیلوژنی از فاصله‌های زوجی؛ پیش‌فرض average.\n"
        "مثال: t=seqlinkage([0.2 0.4 0.4],'average'); "
        "s=t.NumBranches")
    reg("seqneighjoin", b_seqneighjoin,
        "PhyloTree = seqneighjoin(Distances,Method,Names)\n"
        "درخت فیلوژنی با روش neighbor-joining.\n"
        "مثال: t=seqneighjoin([0.3 0.5 0.6],'equivar'); "
        "s=t.NumLeaves")
    reg("hmmestimate", b_hmmestimate,
        "[Trans,Emis] = hmmestimate(seq,states)\n"
        "برآورد بیشینهٔ درست‌نمایی گذار و گسیل HMM.\n"
        "مثال: [tr,em]=hmmestimate([1 2 1],[1 1 2]); "
        "s=tr(1,2)", (-1, 2))
    reg("hmmgenerate", b_hmmgenerate,
        "[seq,states] = hmmgenerate(len,trans,emis)\n"
        "تولید دنباله و حالت از مدل پنهان مارکوف.\n"
        "مثال: [q,st]=hmmgenerate(5,[0 1;1 0],[1 0;0 1]); "
        "s=q(1)", (-1, 2))
    reg("dnds", b_dnds,
        "[Dn,Ds] = dnds(SeqNT1,SeqNT2)\n"
        "نرخ جانشینی ناهم‌معنا و هم‌معنا (Nei-Gojobori).\n"
        "مثال: [dn,ds]=dnds('ATGTTTAAAGGGCCC','ATGTTCAAAGGGCCC'); s=ds", (-1, 2))
    reg("pdbread", b_pdbread,
        "PDBStruct = pdbread(File)\n"
        "خواندن فایل Protein Data Bank در ساختار.\n"
        "مثال: p=[tempname '.pdb']; fid=fopen(p,'w'); "
        "fprintf(fid,'ATOM      1  CA  ALA A   1       "
        "0.000   0.000   0.000  1.00  0.00           C\\n'); "
        "fclose(fid); r=pdbread(p); s=r.Model.Atom(1).X")
    reg("pdbwrite", b_pdbwrite,
        "PDBArray = pdbwrite(File,PDBStruct)\n"
        "نوشتن ساختار PDB در فایل قالب PDB.\n"
        "مثال: p=[tempname '.pdb']; fid=fopen(p,'w'); "
        "fprintf(fid,'ATOM      1  CA  ALA A   1       "
        "0.000   0.000   0.000  1.00  0.00           C\\n'); "
        "fclose(fid); q=[tempname '.pdb']; "
        "lines=pdbwrite(q,pdbread(p)); s=numel(lines)")
    reg("ramachandran", b_ramachandran,
        "RamaStruct = ramachandran(PDBStruct)\n"
        "زاویه‌های پیچشی Phi و Psi و Omega هر باقی‌مانده.\n"
        "مثال: p=[tempname '.pdb']; fid=fopen(p,'w'); "
        "fprintf(fid,'ATOM      1  N   ALA A   1       "
        "0.000   0.000   0.000  1.00  0.00           N\\n'); "
        "fclose(fid); r=ramachandran(pdbread(p)); "
        "s=numel(r.Phi)")
    reg("pdbtransform", b_pdbtransform,
        "PDBStruct = pdbtransform(PDBStruct,Name,Value)\n"
        "تبدیل خطی مختصات ساختار PDB.\n"
        "مثال: p=[tempname '.pdb']; fid=fopen(p,'w'); "
        "fprintf(fid,'ATOM      1  CA  ALA A   1       "
        "0.000   0.000   0.000  1.00  0.00           C\\n'); "
        "fclose(fid); r=pdbtransform(pdbread(p),"
        "'Translation',[1 2 3]); s=r.Model.Atom(1).X")
    reg("pdbsuperpose", b_pdbsuperpose,
        "[PDBStruct,RMSD] = pdbsuperpose(PDBStruct1,PDBStruct2)\n"
        "برهم‌نهی بهینهٔ دو ساختار PDB (Kabsch) و RMSD.\n"
        "مثال: p=[tempname '.pdb']; fid=fopen(p,'w'); "
        "fprintf(fid,['ATOM      1  CA  ALA A   1       "
        "0.000   0.000   0.000  1.00  0.00           C\\n' "
        "'ATOM      2  CA  GLY A   2       3.800   0.000   "
        "0.000  1.00  0.00           C\\n' 'ATOM      3  CA  "
        "SER A   3       0.000   3.800   0.000  1.00  0.00"
        "           C\\n']); fclose(fid); "
        "[r,rmsd]=pdbsuperpose(pdbread(p),pdbread(p)); s=rmsd",
        (-1, 3))
    return S
