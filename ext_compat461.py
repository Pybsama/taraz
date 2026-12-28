"""گام ۴۶۱ (Lane 1) — بستن نقص‌های D1 تا D6 خانوادهٔ
Text Analytics در fuzz458-fa.md، با سند MathWorks.

حکم هر نقص:
D1 دیسپچ بسته شد: tfidf(bag[,documents]) و
encode(bag,documents) و lower/upper(documents) و
string(documents) و join(bag1,bag2) روی ساختار سند/مدل
کار می‌کنند و ورودی غیرسندی به تابع اصلی خانه می‌رسد.
tfidf گزینه‌های مستند TFWeight و IDFWeight و
IDFCorrection و Normalized و DocumentsIn دارد و خروجی
sparse است (مثال سونت مستند: log(154/4)=3.6507). مانده:
class سند و مدل همچنان struct می‌گوید، نه
tokenizedDocument و bagOfWords؛ نوع کلاس تازه معماری
هسته است.
D2 سی همسایهٔ مستند ساخته شد (context تا
wordCloudCounts). دو نام رد و پین شد:
addDependencyDetails به بستهٔ پشتیبانی UDify و
fastTextWordEmbedding به بستهٔ پشتیبانی fastText نیاز
دارد و بی آن‌ها ساخته نمی‌شود.
D3 نام برهنهٔ tokenizedDocument و stopWords (و
bagOfWords و abbreviations مستند) به فهرست mr.py
افزوده شد.
D4 lemma انگلیسی normalizeWords ساخته شد (مثال مستند:
I am building a house به i be build a house و با
addPartOfSpeechDetails واژهٔ building می‌ماند).
Language جز en و mecab همچنان خطای نام‌دارند (مانده).
D5 tokenDetails ستون LineNumber مستند را دارد و
SentenceNumber و PartOfSpeech و Entity و Lemma با
add*Details می‌آیند؛ splitSentences جدول abbreviations
را با چهار Usage مستند (regular و inner و reference و
unit) به کار می‌برد (Dr. Smith یک جمله است).
D6 خروجی cosineSimilarity و bm25Similarity و tfidf و
encode sparse است. مانده: Counts مدل ماتریس کامل
می‌ماند، چون میدان ساختاری خانه و مصرف‌کننده‌های
درونی آن کامل‌اند؛ issparse(bag.Counts) نادرست می‌ماند.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده است): برچسب
POS و Entity قاعده‌محور خانه است؛ فهرست abbreviations و
topLevelDomains زیرمجموعهٔ رایج است و همانی با جدول
MathWorks وارسی نشده؛ فرهنگ correctSpelling زیرمجموعهٔ
خانه است (KnownWords راه کامل است)؛ fitlda Gibbs
قطعی با بذر ثابت خانه است و Solver جز cgs خطای نام‌دار
است؛ trainWordEmbedding هم‌رخدادی PPMI و SVD است نه
skip-gram عصبی؛ wordcloud و textscatter مقدار
برمی‌گردانند و پنجره نمی‌گشایند؛ extractFileText
صورت PDF را ندارد و خطای نام‌دار می‌دهد؛ rouge فقط
روش n-grams را دارد.
"""

import html as _html
import math
import os
import re
import string as _string
import zipfile
from collections import Counter
from html.parser import HTMLParser


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    name_value = H["name_value"]
    multi_out = H["multi_out"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]
    TableArray = H["TableArray"]
    SparseArray = H["SparseArray"]
    cat = "تحلیل متن"

    import mr as _mr
    ORIG = {n: _mr.BUILTINS[n] for n in (
        "tfidf", "encode", "lower", "upper", "string",
        "join", "normalizeWords", "tokenDetails",
        "splitSentences", "cosineSimilarity",
        "bm25Similarity", "topkwords")}
    ORIG_HELP = {n: _mr.BUILTIN_HELP.get(n, "") for n in ORIG}

    STOP = set(
        "i me my we our you your he him his she her it its "
        "they them their what which who this that these "
        "those am is are was were be been being have has "
        "had do does did a an the and but if or because as "
        "until while of at by for with about into through "
        "after above below to from up down in out on off "
        "over under again then once here there when where "
        "why how all any both each few more most other "
        "some such no nor not only own same so than too "
        "very can will just should now".split())

    ABBREV_EN = [
        ("Dr", "inner"), ("Mr", "inner"), ("Mrs", "inner"),
        ("Ms", "inner"), ("Prof", "inner"), ("Sr", "inner"),
        ("Jr", "inner"), ("St", "inner"), ("vs", "inner"),
        ("fig", "reference"), ("Fig", "reference"),
        ("eq", "reference"), ("Eq", "reference"),
        ("ref", "reference"), ("sec", "reference"),
        ("appt", "regular"), ("etc", "regular"),
        ("approx", "regular"), ("dept", "regular"),
        ("est", "regular"), ("inc", "regular"),
        ("ltd", "regular"), ("corp", "regular"),
        ("jan", "regular"), ("feb", "regular"),
        ("mar", "regular"), ("apr", "regular"),
        ("jun", "regular"), ("jul", "regular"),
        ("aug", "regular"), ("sep", "regular"),
        ("sept", "regular"), ("oct", "regular"),
        ("nov", "regular"), ("dec", "regular"),
        ("in", "unit"), ("ft", "unit"), ("cm", "unit"),
        ("mm", "unit"), ("km", "unit"), ("kg", "unit"),
        ("mg", "unit"), ("lb", "unit"), ("oz", "unit"),
        ("sec", "unit"),
    ]
    # sec appears as reference above; keep first (reference)
    _seen = set()
    ABBREV_EN = [x for x in ABBREV_EN
                 if not (x[0] in _seen or _seen.add(x[0]))]
    ABBREV_DE = [(w, "regular") for w in (
        "A.T", "ABl", "Abb", "Abdr", "Abf", "Abfl", "Abh",
        "Abk", "Dr", "Prof", "bzw", "ca", "etc", "Nr")]

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def scalar(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} عددی اسکالر است")
        try:
            arr = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی اسکالر است")
        if arr.size != 1 or not np.all(np.isfinite(arr)):
            err(name, f"{what} عددی اسکالر متناهی است")
        return float(arr.ravel()[0])

    def pos_int(name, v, what):
        x = scalar(name, v, what)
        if x != int(x) or x < 1:
            err(name, f"{what} صحیح مثبت است")
        return int(x)

    def bool_opt(name, v, what):
        t = text_of(v)
        if t is not None:
            s = t.strip().lower()
            if s in ("true", "on"):
                return True
            if s in ("false", "off"):
                return False
            err(name, f"{what} منطقی است")
        x = scalar(name, v, what)
        if x not in (0.0, 1.0):
            err(name, f"{what} منطقی اسکالر است")
        return bool(x)

    def text_opt(name, v, what, allowed=None):
        t = text_of(v)
        if t is None:
            err(name, f"{what} رشته است")
        t = t.strip()
        if allowed is not None:
            for cand in allowed:
                if t.lower() == cand.lower():
                    return cand
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def str_row(words):
        return StringArray([list(words)])

    def str_col(words):
        return StringArray([[w] for w in words]) \
            if words else StringArray([[]])

    def texts_of(name, v, what="متن"):
        t = text_of(v)
        if t is not None:
            return [t]
        if isinstance(v, StringArray):
            return [x for row in v.data for x in row]
        if isinstance(v, CellArray):
            out = []
            for row in v.data:
                for x in row:
                    tx = text_of(x)
                    if tx is None:
                        err(name, f"{what} سلول رشته‌ای است")
                    out.append(tx)
            return out
        err(name, f"{what} رشته یا آرایهٔ رشته یا سلول است")

    # ---------- document / bag structures (step 458) ----------

    def is_docs(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) and "Documents" in v.fields

    def is_bag(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) and "Counts" in v.fields \
            and "NumWords" in v.fields

    def is_ngram_bag(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) and "Counts" in v.fields \
            and "NumNgrams" in v.fields

    def is_any_bag(v):
        return is_bag(v) or is_ngram_bag(v)

    def docs_of(name, v):
        if not is_docs(v):
            err(name, "ورودی tokenizedDocument است")
        cell = v.data[0][0]["Documents"]
        docs = []
        for row in cell.data:
            sa = row[0]
            docs.append(list(sa.data[0]) if sa.data else [])
        return docs

    def make_docs(docs, extra=None):
        vocab = []
        for d in docs:
            for w in d:
                if w not in vocab:
                    vocab.append(w)
        d = {"Vocabulary": str_row(vocab),
             "NumDocuments": np.array([[float(len(docs))]]),
             "Documents": CellArray(
                 [[str_row(x)] for x in docs])}
        if extra:
            d.update(extra)
        return struct_of(d)

    def extra_of(v):
        if not is_docs(v):
            return {}
        return {k: val for k, val in v.data[0][0].items()
                if k not in ("Vocabulary", "NumDocuments",
                             "Documents")}

    def bag_parts(name, v):
        if is_bag(v):
            d = v.data[0][0]
            vocab = list(d["Vocabulary"].data[0]) \
                if d["Vocabulary"].data else []
            return vocab, np.asarray(as_array(d["Counts"]),
                                     float), \
                int(d["NumDocuments"][0, 0])
        if is_ngram_bag(v):
            d = v.data[0][0]
            grams = [tuple(x for x in row if x != "")
                     for row in d["Ngrams"].data]
            return grams, np.asarray(as_array(d["Counts"]),
                                     float), \
                int(d["NumDocuments"][0, 0])
        err(name, "ورودی bagOfWords یا bagOfNgrams است")

    def parse_docs_input(name, v):
        if is_docs(v):
            return docs_of(name, v)
        if isinstance(v, StringArray):
            if v.shape[0] <= 1:
                return [[x for row in v.data for x in row]] \
                    if v.size else [[]]
            return [[x] for x in texts_of(name, v)]
        if isinstance(v, CellArray):
            return [texts_of(name, v)]
        t = text_of(v)
        if t is not None:
            return [[t]]
        err(name, "ورودی سند یا واژه‌های یک سند است")

    def counts_of(docs, vocab):
        idx = {w: j for j, w in enumerate(vocab)}
        C = np.zeros((len(docs), len(vocab)))
        for i, d in enumerate(docs):
            for w in d:
                if w in idx:
                    C[i, idx[w]] += 1
        return C

    def ngram_counts(docs, grams):
        idx = {g: j for j, g in enumerate(grams)}
        C = np.zeros((len(docs), len(grams)))
        lengths = sorted({len(g) for g in grams})
        for i, d in enumerate(docs):
            for L in lengths:
                for s in range(len(d) - L + 1):
                    g = tuple(d[s:s + L])
                    if g in idx:
                        C[i, idx[g]] += 1
        return C

    def encode_counts(name, bag, documents):
        vocab, C, _ = bag_parts(name, bag)
        docs = parse_docs_input(name, documents) \
            if not is_docs(documents) else \
            docs_of(name, documents)
        # string column of texts: tokenise by whitespace
        if isinstance(documents, StringArray) \
                and documents.shape[0] > 1:
            docs = [t.split() for t in texts_of(name,
                                                documents)]
        if is_ngram_bag(bag):
            return ngram_counts(docs, vocab)
        return counts_of(docs, vocab)

    IDF_WEIGHTS = ["textrank", "classic-bm25", "normal",
                   "unary", "smooth", "max", "probabilistic"]

    def idf_of(C, weight, corr):
        N = C.shape[0]
        NT = (C > 0).sum(axis=0).astype(float)
        with np.errstate(divide="ignore", invalid="ignore"):
            if weight == "normal":
                return np.log(N / NT)
            if weight == "unary":
                return np.ones_like(NT)
            if weight == "smooth":
                return np.log(1 + N / NT)
            if weight == "max":
                return np.log(1 + NT.max() / NT) \
                    if NT.size else NT
            if weight == "probabilistic":
                return np.log((N - NT) / NT)
            base = np.log((N - NT + 0.5) / (NT + 0.5))
            if weight == "classic-bm25":
                return base
            avg = base.mean() if base.size else 0.0
            return np.where(NT <= N / 2, base, corr * avg)

    def tf_of(C, weight):
        if weight == "raw":
            return C.astype(float)
        if weight == "binary":
            return (C > 0).astype(float)
        return np.where(C > 0,
                        1 + np.log(np.maximum(C, 1)), 0.0)

    def sparse_of(M):
        return SparseArray(np.asarray(M, dtype=float))

    # ---------- D1 dispatch ----------

    def b_tfidf(it, a):
        if not a or not is_any_bag(a[0]):
            return ORIG["tfidf"](it, a)
        rest = list(a[1:])
        documents = None
        if rest and not (text_of(rest[0]) is not None
                         and text_of(rest[0]).strip().lower()
                         in ("tfweight", "idfweight",
                             "idfcorrection", "normalized",
                             "documentsin", "forcecelloutput")):
            documents = rest[0]
            rest = rest[1:]
        opts = name_value(
            "tfidf", rest,
            ["TFWeight", "IDFWeight", "IDFCorrection",
             "Normalized", "DocumentsIn", "ForceCellOutput"])
        tfw = text_opt("tfidf", opts["TFWeight"], "TFWeight",
                       ["raw", "binary", "log"]).lower() \
            if "TFWeight" in opts else "raw"
        idfw = text_opt("tfidf", opts["IDFWeight"],
                        "IDFWeight", IDF_WEIGHTS).lower() \
            if "IDFWeight" in opts else "normal"
        corr = scalar("tfidf", opts["IDFCorrection"],
                      "IDFCorrection") \
            if "IDFCorrection" in opts else 0.25
        if corr < 0:
            err("tfidf", "IDFCorrection نامنفی است")
        normalized = bool_opt("tfidf", opts["Normalized"],
                              "Normalized") \
            if "Normalized" in opts else False
        docs_in = text_opt("tfidf", opts["DocumentsIn"],
                           "DocumentsIn",
                           ["rows", "columns"]).lower() \
            if "DocumentsIn" in opts else "rows"
        if "ForceCellOutput" in opts and bool_opt(
                "tfidf", opts["ForceCellOutput"],
                "ForceCellOutput"):
            err("tfidf",
                "ForceCellOutput true ساخته نشده است")
        _, C, _ = bag_parts("tfidf", a[0])
        w = idf_of(C, idfw, corr)
        X = C if documents is None else encode_counts(
            "tfidf", a[0], documents)
        M = tf_of(X, tfw) * w
        if normalized:
            nrm = np.linalg.norm(M, axis=1, keepdims=True)
            M = np.where(nrm > 0, M / np.where(nrm > 0,
                                               nrm, 1), 0.0)
        if docs_in == "columns":
            M = M.T
        return sparse_of(M)

    def b_encode(it, a):
        if len(a) >= 2 and is_any_bag(a[0]):
            need("encode", a, 2, 2)
            return sparse_of(encode_counts("encode", a[0],
                                           a[1]))
        return ORIG["encode"](it, a)

    def case_docs(name, v, fn):
        docs = docs_of(name, v)
        return make_docs([[fn(w) for w in d] for d in docs])

    def b_lower(it, a):
        if a and is_docs(a[0]):
            need("lower", a, 1, 1)
            return case_docs("lower", a[0], str.lower)
        return ORIG["lower"](it, a)

    def b_upper(it, a):
        if a and is_docs(a[0]):
            need("upper", a, 1, 1)
            return case_docs("upper", a[0], str.upper)
        return ORIG["upper"](it, a)

    def b_string(it, a):
        if a and is_docs(a[0]):
            need("string", a, 1, 1)
            docs = docs_of("string", a[0])
            return str_col([" ".join(d) for d in docs])
        return ORIG["string"](it, a)

    def b_join(it, a):
        if len(a) >= 2 and is_any_bag(a[0]) \
                and is_any_bag(a[1]):
            if is_bag(a[0]) != is_bag(a[1]):
                err("join",
                    "دو مدل هم‌نوع‌اند: هر دو واژه یا هر دو "
                    "n-gram")
            vocab = []
            blocks = []
            total_docs = 0
            for bag in a:
                if not is_any_bag(bag):
                    err("join", "همهٔ ورودی‌ها مدل bag‌اند")
                v, C, n = bag_parts("join", bag)
                blocks.append((v, C))
                total_docs += n
                for w in v:
                    if w not in vocab:
                        vocab.append(w)
            rows = []
            for v, C in blocks:
                M = np.zeros((C.shape[0], len(vocab)))
                pos = {w: j for j, w in enumerate(vocab)}
                for j, w in enumerate(v):
                    M[:, pos[w]] = C[:, j]
                rows.append(M)
            C = np.vstack(rows) if rows else np.zeros((0, 0))
            if is_bag(a[0]):
                return struct_of({
                    "NumWords": np.array(
                        [[float(len(vocab))]]),
                    "Counts": C,
                    "Vocabulary": str_row(vocab),
                    "NumDocuments": np.array(
                        [[float(total_docs)]])})
            maxn = max((len(g) for g in vocab), default=2)
            words = []
            for g in vocab:
                for w in g:
                    if w not in words:
                        words.append(w)
            return struct_of({
                "Counts": C,
                "Vocabulary": str_row(words),
                "Ngrams": StringArray(
                    [list(g) + [""] * (maxn - len(g))
                     for g in vocab]) if vocab
                else StringArray([[]]),
                "NgramLengths": np.array(
                    [sorted({len(g) for g in vocab}) or [2]],
                    float),
                "NumNgrams": np.array([[float(len(vocab))]]),
                "NumDocuments": np.array(
                    [[float(total_docs)]])})
        return ORIG["join"](it, a)

    def b_cosine(it, a):
        return sparse_of(as_array(
            ORIG["cosineSimilarity"](it, a)))

    def b_bm25(it, a):
        return sparse_of(as_array(
            ORIG["bm25Similarity"](it, a)))

    # ---------- D4 lemma + POS ----------

    IRREGULAR = {
        "am": "be", "is": "be", "are": "be", "was": "be",
        "were": "be", "been": "be", "being": "be",
        "has": "have", "had": "have", "having": "have",
        "does": "do", "did": "do", "done": "do",
        "went": "go", "gone": "go", "goes": "go",
        "children": "child", "men": "man", "women": "woman",
        "people": "person", "teeth": "tooth",
        "feet": "foot", "mice": "mouse", "geese": "goose",
        "better": "good", "best": "good", "worse": "bad",
        "worst": "bad", "ran": "run", "saw": "see",
        "seen": "see", "took": "take", "taken": "take",
        "gave": "give", "given": "give", "wrote": "write",
        "written": "write", "spoke": "speak",
        "spoken": "speak", "broke": "break",
        "broken": "break", "chose": "choose",
        "chosen": "choose", "drove": "drive",
        "driven": "drive", "ate": "eat", "eaten": "eat",
        "fell": "fall", "fallen": "fall", "grew": "grow",
        "grown": "grow", "knew": "know", "known": "know",
        "thought": "think", "brought": "bring",
        "bought": "buy", "caught": "catch",
        "taught": "teach", "found": "find", "left": "leave",
        "felt": "feel", "kept": "keep", "held": "hold",
        "stood": "stand", "heard": "hear", "let": "let",
        "met": "meet", "paid": "pay", "sat": "sit",
        "sold": "sell", "told": "tell", "won": "win",
        "lost": "lose", "sent": "send", "built": "build",
        "lives": "life", "wives": "wife", "wolves": "wolf",
        "leaves": "leaf", "knives": "knife",
        "tomatoes": "tomato", "potatoes": "potato",
        "heroes": "hero", "data": "datum",
        "indices": "index", "matrices": "matrix",
        "analyses": "analysis", "criteria": "criterion",
        "phenomena": "phenomenon",
    }

    def lemma_of(word, pos=None):
        if not word.isalpha():
            return word
        w = word.lower()
        if w in IRREGULAR:
            return IRREGULAR[w]
        if pos == "noun" and w.endswith("ing"):
            return w
        if len(w) > 4 and w.endswith("ies"):
            return w[:-3] + "y"
        if len(w) > 5 and w.endswith("ing"):
            stem = w[:-3]
            if len(stem) >= 2 and stem[-1] == stem[-2] \
                    and stem[-1] not in "aeioulsz":
                return stem[:-1]
            if stem.endswith(("mak", "tak", "writ", "com",
                              "giv", "driv", "us", "clos",
                              "danc", "mov", "liv", "lov")):
                return stem + "e"
            return stem
        if len(w) > 4 and w.endswith("ied"):
            return w[:-3] + "y"
        if len(w) > 4 and w.endswith("ed"):
            stem = w[:-2]
            if len(stem) >= 2 and stem[-1] == stem[-2] \
                    and stem[-1] not in "aeioulsz":
                return stem[:-1]
            if stem.endswith(("mak", "lik", "us", "clos",
                              "mov", "liv", "lov", "danc")):
                return stem + "e"
            return stem
        if len(w) > 3 and w.endswith("es") and \
                w[-3] in "sxz" or w.endswith(("ches", "shes")):
            return w[:-2]
        if len(w) > 3 and w.endswith("s") \
                and not w.endswith(("ss", "us", "is")):
            return w[:-1]
        return w

    DET = set("the a an this that these those each every "
              "any some no my your his her its our their".split())
    PRON = set("i you he she it we they me him us them who "
               "whom what which myself yourself himself "
               "herself itself ourselves themselves".split())
    PREP = set("of at by for with about against between "
               "into through during before after above below "
               "to from up down in out on off over under "
               "again further then once here there when where "
               "why how as until while per via within "
               "without upon among".split())
    CONJ = set("and but or nor so yet although because if "
               "unless since whereas".split())
    AUX = set("am is are was were be been being have has "
              "had having do does did doing will would shall "
              "should can could may might must".split())
    VERBS = set("build builds run runs make makes take "
                "takes see sees go goes come comes give gives "
                "write writes read reads analyze analyzes "
                "contain contains provide provides correct "
                "corrects jump jumps sit sits stand stands "
                "work works play plays look looks use uses "
                "show shows find finds keep keeps let lets "
                "begin begins help helps talk talks turn "
                "turns start starts".split())

    def pos_of(word, prev=None, sentence_start=False):
        if all(c in _string.punctuation for c in word):
            return "punctuation"
        if re.fullmatch(r"\d+(?:\.\d+)?", word):
            return "number"
        w = word.lower()
        if w in DET:
            return "determiner"
        if w in PRON:
            return "pronoun"
        if w in AUX:
            return "auxiliary-verb"
        if w in CONJ:
            return "conjunction"
        if w in PREP:
            return "preposition"
        if w.endswith("ly") and len(w) > 3:
            return "adverb"
        if prev is not None and prev.lower() in DET \
                and w.endswith("ing"):
            return "noun"
        if w in VERBS or (w.endswith(("ing", "ed"))
                          and len(w) > 4):
            return "verb"
        if w.endswith(("ous", "ful", "less", "able", "ible",
                       "ive", "al", "ic", "ish")) \
                and len(w) > 4:
            return "adjective"
        if word[:1].isupper() and not sentence_start:
            return "noun"
        return "noun"

    def sentence_numbers(docs):
        out = []
        for d in docs:
            nums, cur = [], 1
            for w in d:
                nums.append(float(cur))
                if w in (".", "!", "?"):
                    cur += 1
            out.append(nums)
        return out

    def detail_cell(rows):
        return CellArray([[str_row(r)] for r in rows])

    def detail_rows(v, field, docs):
        if not is_docs(v) or field not in v.data[0][0]:
            return None
        cell = v.data[0][0][field]
        rows = []
        for row in cell.data:
            sa = row[0]
            rows.append(list(sa.data[0]) if sa.data else [])
        if len(rows) != len(docs) or any(
                len(r) != len(d) for r, d in zip(rows, docs)):
            return None
        return rows

    def add_details(name, a, field, make_rows,
                    extra_opts=()):
        need(name, a, 1)
        opts = name_value(name, list(a[1:]),
                          ["DiscardKnownValues", "Language",
                           "Abbreviations", "TopLevelDomains"]
                          + list(extra_opts))
        if "Language" in opts:
            lang = text_opt(name, opts["Language"],
                            "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err(name, f"Language {lang} ساخته نشده است؛ "
                          "فقط en هست")
        if "DiscardKnownValues" in opts:
            bool_opt(name, opts["DiscardKnownValues"],
                     "DiscardKnownValues")
        docs = docs_of(name, a[0])
        extra = extra_of(a[0])
        extra[field] = make_rows(docs, opts)
        return make_docs(docs, extra)

    def b_add_sentence(it, a):
        def make(docs, opts):
            nums = sentence_numbers(docs)
            return CellArray(
                [[np.array([r], float) if r
                  else np.zeros((1, 0))] for r in nums])
        return add_details("addSentenceDetails", a,
                           "SentenceNumbers461", make)

    def b_add_type(it, a):
        def make(docs, opts):
            return detail_cell(
                [[token_type(w) for w in d] for d in docs])
        return add_details("addTypeDetails", a,
                           "Type461", make)

    def token_type(tok):
        if re.fullmatch(r"https?://[^\s]+", tok):
            return "web-address"
        if re.fullmatch(
                r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+"
                r"\.[A-Za-z]{2,}", tok):
            return "email-address"
        if re.fullmatch(r"#[A-Za-z0-9_]+", tok):
            return "hashtag"
        if re.fullmatch(r"@[A-Za-z0-9_]+", tok):
            return "at-mention"
        if re.fullmatch(r"[:;=8][-o^']?[)D(Pp/\\|]", tok):
            return "emoticon"
        if tok.isalpha():
            return "letters"
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            return "numbers"
        if all(c in _string.punctuation for c in tok):
            return "punctuation"
        return "other"

    def pos_rows(docs):
        rows = []
        for d in docs:
            row, start = [], True
            for i, w in enumerate(d):
                row.append(pos_of(
                    w, d[i - 1] if i else None, start))
                start = w in (".", "!", "?")
            rows.append(row)
        return rows

    def b_add_pos(it, a):
        def make(docs, opts):
            return detail_cell(pos_rows(docs))
        out = add_details("addPartOfSpeechDetails", a,
                          "PartOfSpeech461", make)
        # documented: also adds sentence information
        docs = docs_of("addPartOfSpeechDetails", out)
        extra = extra_of(out)
        if "SentenceNumbers461" not in extra:
            nums = sentence_numbers(docs)
            extra["SentenceNumbers461"] = CellArray(
                [[np.array([r], float) if r
                  else np.zeros((1, 0))] for r in nums])
            out = make_docs(docs, extra)
        return out

    def b_add_entity(it, a):
        def make(docs, opts):
            rows = []
            for d in docs:
                row, start = [], True
                for w in d:
                    if w[:1].isupper() and w.isalpha() \
                            and not start:
                        row.append("person")
                    else:
                        row.append("O")
                    start = w in (".", "!", "?")
                rows.append(row)
            return detail_cell(rows)
        return add_details("addEntityDetails", a,
                           "Entity461", make)

    def b_add_lemma(it, a):
        def make(docs, opts):
            return detail_cell(
                [[lemma_of(w) for w in d] for d in docs])
        return add_details("addLemmaDetails", a,
                           "Lemma461", make)

    def b_add_language(it, a):
        def make(docs, opts):
            return detail_cell(
                [["en"] * len(d) for d in docs])
        return add_details("addLanguageDetails", a,
                           "Language461", make)

    def b_normalize(it, a):
        if not a:
            return ORIG["normalizeWords"](it, a)
        opts = name_value("normalizeWords", list(a[1:]),
                          ["Style", "Language"])
        style = text_opt("normalizeWords", opts["Style"],
                         "Style", ["stem", "lemma"]).lower() \
            if "Style" in opts else "stem"
        if style != "lemma":
            return ORIG["normalizeWords"](it, a)
        if "Language" in opts:
            lang = text_opt("normalizeWords",
                            opts["Language"], "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("normalizeWords",
                    f"Language {lang} ساخته نشده است؛ "
                    "فقط en هست")
        v = a[0]
        if is_docs(v):
            docs = docs_of("normalizeWords", v)
            pos = detail_rows(v, "PartOfSpeech461", docs)
            out = []
            for i, d in enumerate(docs):
                out.append([
                    lemma_of(w, pos[i][j] if pos else None)
                    if w.isalpha() else w
                    for j, w in enumerate(d)])
            return make_docs(out)
        if isinstance(v, StringArray):
            return StringArray(
                [[lemma_of(x) if x.isalpha() else x
                  for x in row] for row in v.data])
        if isinstance(v, CellArray):
            words = texts_of("normalizeWords", v)
            return CellArray([[lemma_of(w) for w in words]])
        t = text_of(v)
        if t is not None:
            return lemma_of(t) if t.isalpha() else t
        err("normalizeWords", "ورودی سند یا واژه‌هاست")

    def b_token_details(it, a):
        need("tokenDetails", a, 1, 1)
        if not is_docs(a[0]):
            return ORIG["tokenDetails"](it, a)
        docs = docs_of("tokenDetails", a[0])
        sent = None
        if "SentenceNumbers461" in a[0].data[0][0]:
            cell = a[0].data[0][0]["SentenceNumbers461"]
            rows = [list(np.asarray(row[0], float).ravel())
                    for row in cell.data]
            if len(rows) == len(docs) and all(
                    len(r) == len(d)
                    for r, d in zip(rows, docs)):
                sent = rows
        pos = detail_rows(a[0], "PartOfSpeech461", docs)
        ent = detail_rows(a[0], "Entity461", docs)
        lem = detail_rows(a[0], "Lemma461", docs)
        types = detail_rows(a[0], "Type461", docs)
        toks, nums, lines, tys, langs = [], [], [], [], []
        snums, poss, ents, lems = [], [], [], []
        for i, d in enumerate(docs):
            for j, w in enumerate(d):
                toks.append(w)
                nums.append(float(i + 1))
                lines.append(1.0)
                tys.append(types[i][j] if types
                           else token_type(w))
                langs.append("en")
                if sent is not None:
                    snums.append(float(sent[i][j]))
                if pos is not None:
                    poss.append(pos[i][j])
                if ent is not None:
                    ents.append(ent[i][j])
                if lem is not None:
                    lems.append(lem[i][j])

        def num_col(vals):
            return np.array([[x] for x in vals]).reshape(-1, 1) \
                if vals else np.zeros((0, 1))

        names = ["Token", "DocumentNumber"]
        cols = [str_col(toks), num_col(nums)]
        if sent is not None:
            names.append("SentenceNumber")
            cols.append(num_col(snums))
        names += ["LineNumber", "Type", "Language"]
        cols += [num_col(lines), str_col(tys),
                 str_col(langs)]
        if pos is not None:
            names.append("PartOfSpeech")
            cols.append(str_col(poss))
        if ent is not None:
            names.append("Entity")
            cols.append(str_col(ents))
        if lem is not None:
            names.append("Lemma")
            cols.append(str_col(lems))
        return TableArray(names, cols)

    # ---------- D5 sentence splitting ----------

    def split_sentences_text(text, abbrev=None):
        table = dict(ABBREV_EN if abbrev is None else abbrev)
        sents, start, i, n = [], 0, 0, len(text)
        while i < n:
            c = text[i]
            if c in ".!?":
                j = i + 1
                while j < n and text[j] in ".!?\"')":
                    j += 1
                rest = text[j:]
                if rest.strip() == "":
                    break
                if not rest[:1].isspace():
                    i = j
                    continue
                nxt = rest.strip().split(None, 1)[0] \
                    if rest.strip() else ""
                if c == ".":
                    m = re.search(r"([A-Za-z]+)$",
                                  text[start:i])
                    word = m.group(1) if m else ""
                    usage = table.get(word) or table.get(
                        word.lower()) or table.get(
                        word.capitalize())
                    if usage == "inner":
                        i = j
                        continue
                    if usage == "reference" and re.match(
                            r"\d", nxt):
                        i = j
                        continue
                    if usage == "regular" and not (
                            nxt[:1].isupper()):
                        i = j
                        continue
                    if usage == "unit":
                        before = text[start:i].strip().split()
                        prev_num = len(before) >= 2 and \
                            re.fullmatch(
                                r"\d+(?:\.\d+)?", before[-2])
                        if prev_num and not nxt[:1].isupper():
                            i = j
                            continue
                    if len(word) == 1 and word.isupper():
                        i = j
                        continue
                sents.append(text[start:j].strip())
                start = j
                i = j
                continue
            i += 1
        tail = text[start:].strip()
        if tail:
            sents.append(tail)
        return [s for s in sents if s]

    def b_split_sentences(it, a):
        need("splitSentences", a, 1)
        opts = name_value("splitSentences", list(a[1:]),
                          ["Abbreviations", "Language"])
        if "Language" in opts:
            lang = text_opt("splitSentences",
                            opts["Language"], "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang not in ("en", "de"):
                err("splitSentences",
                    f"Language {lang} ساخته نشده است")
            abbrev = ABBREV_DE if lang == "de" else ABBREV_EN
        else:
            abbrev = ABBREV_EN
        if "Abbreviations" in opts:
            v = opts["Abbreviations"]
            if isinstance(v, TableArray):
                ab = texts_of("splitSentences",
                              v.data["Abbreviation"]
                              if isinstance(v.data, dict)
                              else v.columns[0])
                abbrev = [(x.rstrip("."), "inner")
                          for x in ab]
            else:
                abbrev = [(x.rstrip("."), "inner") for x in
                          texts_of("splitSentences", v)]
        t = text_of(a[0])
        if t is None and isinstance(a[0], StringArray) \
                and a[0].size == 1:
            t = a[0].data[0][0]
        if t is None:
            err("splitSentences", "ورودی متن اسکالر است")
        return str_col(split_sentences_text(t, abbrev))

    def b_abbreviations(it, a):
        opts = name_value("abbreviations", list(a),
                          ["Language"])
        lang = text_opt("abbreviations", opts["Language"],
                        "Language",
                        ["en", "ja", "de", "ko"]).lower() \
            if "Language" in opts else "en"
        rows = {"en": ABBREV_EN, "de": ABBREV_DE,
                "ja": [], "ko": []}[lang]
        return TableArray(
            ["Abbreviation", "Usage"],
            [str_col([r[0] for r in rows]),
             str_col([r[1] for r in rows])])

    def b_top_level_domains(it, a):
        need("topLevelDomains", a, 0, 0)
        return str_row(
            "com org net edu gov mil int io co ai app dev "
            "info biz name pro uk de jp kr ir fr it es nl "
            "se no fi dk ch at be nz au ca us me tv cc "
            "xyz online site tech store blog news".split())

    def b_corpus_language(it, a):
        need("corpusLanguage", a, 1, 1)
        if is_docs(a[0]):
            text = " ".join(w for d in docs_of(
                "corpusLanguage", a[0]) for w in d)
        else:
            text = " ".join(texts_of("corpusLanguage", a[0]))
        if re.search(r"[\u3040-\u30ff]", text):
            return "ja"
        if re.search(r"[\uac00-\ud7a3]", text):
            return "ko"
        words = set(re.findall(r"[A-Za-zÄÖÜäöüß]+",
                               text.lower()))
        german = {"der", "die", "das", "und", "ist", "ein",
                  "eine", "nicht", "mit", "für", "auf", "den",
                  "von", "zu", "im", "am"}
        if re.search(r"[äöüß]", text.lower()) or \
                len(words & german) >= 2:
            return "de"
        return "en"

    # ---------- D2 neighbours ----------

    def b_context(it, a):
        need("context", a, 2)
        docs = docs_of("context", a[0])
        rest = list(a[2:])
        length = 5
        if rest and text_of(rest[0]) is None and not isinstance(
                rest[0], (CellArray, StructArray,
                          StringArray)):
            length = pos_int("context", rest[0],
                             "contextLength")
            rest = rest[1:]
        opts = name_value("context", rest,
                          ["CaseSensitive", "SourceText"])
        case = bool_opt("context", opts["CaseSensitive"],
                        "CaseSensitive") \
            if "CaseSensitive" in opts else True
        if "SourceText" in opts:
            err("context", "SourceText ساخته نشده است")
        target = texts_of("context", a[1], "word")
        if not target:
            err("context", "word تهی نیست")
        ctx, docnums, words = [], [], []
        for i, d in enumerate(docs):
            for s in range(len(d) - len(target) + 1):
                seg = d[s:s + len(target)]
                hit = seg == target if case else \
                    [x.lower() for x in seg] == \
                    [x.lower() for x in target]
                if hit:
                    lo = max(0, s - length)
                    hi = min(len(d), s + len(target)
                             + length)
                    ctx.append(" ".join(d[lo:hi]))
                    docnums.append(float(i + 1))
                    words.append(" ".join(seg))
        return TableArray(
            ["Context", "Document", "Word"],
            [str_col(ctx),
             np.array([[x] for x in docnums]).reshape(-1, 1)
             if docnums else np.zeros((0, 1)),
             str_col(words)])

    def b_docfun(it, a):
        need("docfun", a, 2, 2)
        if type(a[0]).__name__ == "FunctionHandle":
            fun, v = a[0], a[1]
        elif type(a[1]).__name__ == "FunctionHandle":
            fun, v = a[1], a[0]
        else:
            err("docfun", "ورودی نخست دستگیرهٔ تابع است")
        docs = docs_of("docfun", v)
        out = []
        for d in docs:
            row = []
            for w in d:
                r = it.call_handle(fun, [w], 1)
                t = text_of(r)
                if t is None and isinstance(r, StringArray) \
                        and r.size == 1:
                    t = r.data[0][0]
                if t is None:
                    err("docfun",
                        "خروجی تابع برای هر واژه رشته است")
                row.append(t)
            out.append(row)
        return make_docs(out)

    DICTIONARY = set((
        "a about above across after again against all also "
        "an and another any are as at be because been before "
        "being below between both but by can cannot cat "
        "containing correct could day document dog each "
        "example first for from function functions get good "
        "has have he her here him his house how if in into "
        "is it its just know last learn like long look made "
        "make many may more most much must my new no not "
        "now of off often old on once one only or other "
        "our out over own part people place point public "
        "put read really right run same saw say school see "
        "sentence set she short should show side small so "
        "some something spell spelling still such system "
        "table take text than that the their them then "
        "there these they thing think this those though "
        "thought three through time to together too took "
        "toolbox two typos under until up us use very want "
        "was water way we week well went were what when "
        "where which while who why will with word words "
        "work world would write year you young your "
        "analysis analyze brown build building cat data "
        "fast fox jumped lazy learning machine model "
        "provides quick reference running second simple "
        "summary").split()) | STOP

    def edit_dist(x, y):
        prev = list(range(len(y) + 1))
        for i, ca in enumerate(x, 1):
            cur = [i]
            for j, cb in enumerate(y, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                               prev[j - 1] + (ca != cb)))
            prev = cur
        return prev[-1]

    def correct_word(w, dictionary):
        if not w.isalpha() or w.lower() in dictionary:
            return w, True
        limit = 1 if len(w) <= 4 else 2
        best, bestd = None, limit + 1
        for cand in sorted(dictionary):
            if abs(len(cand) - len(w)) > limit:
                continue
            d = edit_dist(w.lower(), cand)
            if d < bestd:
                best, bestd = cand, d
        if best is None:
            return w, False
        if w[:1].isupper():
            best = best.capitalize()
        return best, True

    def b_correct_spelling(it, a):
        need("correctSpelling", a, 1)
        opts = name_value(
            "correctSpelling", list(a[1:]),
            ["KnownWords", "Language",
             "ExtensionDictionary"])
        if "Language" in opts:
            lang = text_opt("correctSpelling",
                            opts["Language"], "Language",
                            ["en", "de", "ko"]).lower()
            if lang != "en":
                err("correctSpelling",
                    f"Language {lang} ساخته نشده است")
        dictionary = set(DICTIONARY)
        if "KnownWords" in opts:
            dictionary |= {w.lower() for w in texts_of(
                "correctSpelling", opts["KnownWords"],
                "KnownWords")}
        if "ExtensionDictionary" in opts:
            path = text_opt("correctSpelling",
                            opts["ExtensionDictionary"],
                            "ExtensionDictionary")
            if not os.path.isfile(path):
                err("correctSpelling",
                    f"ExtensionDictionary {path!r} یافت نشد")
            with open(path, encoding="utf-8",
                      errors="replace") as fh:
                for line in fh:
                    w = line.strip().split("/")[0]
                    if w.isalpha():
                        dictionary.add(w.lower())
        unknown = []

        def fix(words):
            out = []
            for w in words:
                fixed, known = correct_word(w, dictionary)
                if not known and w not in unknown:
                    unknown.append(w)
                out.append(fixed)
            return out

        v = a[0]
        if is_docs(v):
            result = make_docs([fix(d) for d in docs_of(
                "correctSpelling", v)])
        elif isinstance(v, StringArray):
            result = StringArray(
                [fix(list(row)) for row in v.data])
        elif isinstance(v, CellArray):
            result = CellArray([fix(texts_of(
                "correctSpelling", v))])
        else:
            t = text_of(v)
            if t is None:
                err("correctSpelling",
                    "ورودی سند یا واژه‌هاست")
            result = fix([t])[0]
        return multi_out(it, [result, str_col(unknown)])

    def cand_refs(name, a):
        need(name, a, 2)
        cand = parse_docs_input(name, a[0])
        if len(cand) != 1:
            err(name, "candidate سند اسکالر است")
        refs = docs_of(name, a[1]) if is_docs(a[1]) else \
            parse_docs_input(name, a[1])
        return cand[0], refs, list(a[2:])

    def ngram_counter(words, n):
        return Counter(tuple(words[i:i + n])
                       for i in range(len(words) - n + 1))

    def b_bleu(it, a):
        cand, refs, rest = cand_refs("bleuEvaluationScore",
                                     a)
        opts = name_value("bleuEvaluationScore", rest,
                          ["NgramWeights"])
        if "NgramWeights" in opts:
            wv = np.asarray(as_array(opts["NgramWeights"]),
                            float).ravel()
            if wv.size == 0 or np.any(wv < 0) or \
                    abs(wv.sum() - 1) > 1e-9:
                err("bleuEvaluationScore",
                    "NgramWeights نامنفی با مجموع 1 است")
            weights = list(wv)
        else:
            weights = [0.25] * 4
        if not cand or not refs:
            return np.array([[0.0]])
        logp = 0.0
        for n, w in enumerate(weights, 1):
            if w == 0:
                continue
            cc = ngram_counter(cand, n)
            total = sum(cc.values())
            if total == 0:
                return np.array([[0.0]])
            clipped = 0
            for gram, cnt in cc.items():
                clipped += min(cnt, max(
                    (ngram_counter(r, n).get(gram, 0)
                     for r in refs), default=0))
            if clipped == 0:
                return np.array([[0.0]])
            logp += w * math.log(clipped / total)
        ref_len = min(refs, key=lambda r: (
            abs(len(r) - len(cand)), len(r)))
        bp = 1.0 if len(cand) > len(ref_len) else \
            math.exp(1 - len(ref_len) / len(cand)) \
            if cand else 0.0
        return np.array([[bp * math.exp(logp)]])

    def b_rouge(it, a):
        cand, refs, rest = cand_refs("rougeEvaluationScore",
                                     a)
        opts = name_value(
            "rougeEvaluationScore", rest,
            ["ROUGEMethod", "NgramLength", "SkipDistance"])
        method = text_opt("rougeEvaluationScore",
                          opts["ROUGEMethod"], "ROUGEMethod",
                          ["n-grams",
                           "longest-common-subsequences",
                           "weighted-subsequences",
                           "skip-bigrams",
                           "skip-bigrams-and-unigrams"]
                          ).lower() \
            if "ROUGEMethod" in opts else "n-grams"
        if method != "n-grams":
            err("rougeEvaluationScore",
                f"ROUGEMethod {method} ساخته نشده است؛ "
                "n-grams هست")
        n = pos_int("rougeEvaluationScore",
                    opts["NgramLength"], "NgramLength") \
            if "NgramLength" in opts else 1
        if "SkipDistance" in opts:
            pos_int("rougeEvaluationScore",
                    opts["SkipDistance"], "SkipDistance")
        if not refs or max(len(r) for r in refs) < n:
            return np.array([[float("nan")]])
        if len(cand) < n:
            return np.array([[0.0]])
        cc = ngram_counter(cand, n)
        best = 0.0
        for r in refs:
            rc = ngram_counter(r, n)
            total = sum(rc.values())
            if total == 0:
                continue
            overlap = sum(min(cnt, cc.get(g, 0))
                          for g, cnt in rc.items())
            best = max(best, overlap / total)
        return np.array([[best]])

    def b_rake(it, a):
        need("rakeKeywords", a, 1)
        opts = name_value(
            "rakeKeywords", list(a[1:]),
            ["MaxNumKeywords", "Delimiters",
             "MergingDelimiters", "StopWords", "Language"])
        if "Language" in opts:
            lang = text_opt("rakeKeywords", opts["Language"],
                            "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("rakeKeywords",
                    f"Language {lang} ساخته نشده است")
        maxk = pos_int("rakeKeywords",
                       opts["MaxNumKeywords"],
                       "MaxNumKeywords") \
            if "MaxNumKeywords" in opts else None
        stops = {w.lower() for w in texts_of(
            "rakeKeywords", opts["StopWords"], "StopWords")} \
            if "StopWords" in opts else STOP
        docs = docs_of("rakeKeywords", a[0]) \
            if is_docs(a[0]) else parse_docs_input(
                "rakeKeywords", a[0])
        rows = []
        for i, d in enumerate(docs):
            phrases, cur = [], []
            for w in d:
                if w.lower() in stops or not any(
                        c.isalnum() for c in w):
                    if cur:
                        phrases.append(cur)
                        cur = []
                else:
                    cur.append(w)
            if cur:
                phrases.append(cur)
            freq, degree = Counter(), Counter()
            for p in phrases:
                for w in p:
                    freq[w] += 1
                    degree[w] += len(p) - 1
            scored = []
            seen = set()
            for p in phrases:
                key = tuple(p)
                if key in seen:
                    continue
                seen.add(key)
                score = sum((degree[w] + freq[w]) / freq[w]
                            for w in p)
                scored.append((p, score))
            scored.sort(key=lambda x: -x[1])
            if maxk is not None:
                scored = scored[:maxk]
            for p, score in scored:
                rows.append((p, i + 1, score))
        width = max((len(r[0]) for r in rows), default=1)
        kw = StringArray(
            [r[0] + [""] * (width - len(r[0]))
             for r in rows]) if rows else StringArray([[]])
        return TableArray(
            ["Keyword", "DocumentNumber", "Score"],
            [kw,
             np.array([[float(r[1])] for r in rows])
             .reshape(-1, 1) if rows else np.zeros((0, 1)),
             np.array([[r[2]] for r in rows]).reshape(-1, 1)
             if rows else np.zeros((0, 1))])

    def doc_counts(name, v):
        if is_any_bag(v):
            vocab, C, _ = bag_parts(name, v)
            labels = [" ".join(x) if isinstance(x, tuple)
                      else x for x in vocab]
            return labels, C
        docs = docs_of(name, v) if is_docs(v) else \
            parse_docs_input(name, v)
        vocab = []
        for d in docs:
            for w in d:
                if w not in vocab:
                    vocab.append(w)
        return vocab, counts_of(docs, vocab)

    def pagerank(sim):
        n = sim.shape[0]
        if n == 0:
            return np.zeros((0, 1))
        S = sim.copy()
        np.fill_diagonal(S, 0.0)
        rs = S.sum(axis=1, keepdims=True)
        P = np.where(rs > 0, S / np.where(rs > 0, rs, 1),
                     1.0 / n)
        scores = np.ones(n) / n
        for _ in range(200):
            new = 0.15 / n + 0.85 * (P.T @ scores)
            if np.max(np.abs(new - scores)) < 1e-12:
                scores = new
                break
            scores = new
        return scores.reshape(-1, 1)

    def textrank_of_counts(C):
        if C.shape[0] == 0:
            return np.zeros((0, 1))
        A = tf_of(C, "raw") * idf_of(C, "normal", 0.25)
        nrm = np.linalg.norm(A, axis=1)
        den = np.outer(nrm, nrm)
        sim = np.where(den > 0,
                       A @ A.T / np.where(den > 0, den, 1),
                       0.0)
        return pagerank(sim)

    def b_textrank_scores(it, a):
        need("textrankScores", a, 1, 1)
        _, C = doc_counts("textrankScores", a[0])
        return textrank_of_counts(C)

    def b_extract_summary(it, a):
        need("extractSummary", a, 1)
        rest = list(a[1:])
        max_sent = 3
        if rest and text_of(rest[0]) is None and not isinstance(
                rest[0], (CellArray, StructArray,
                          StringArray)):
            max_sent = pos_int("extractSummary", rest[0],
                               "numSentences")
            rest = rest[1:]
        opts = name_value(
            "extractSummary", rest,
            ["MaxNumSentences", "NumSentences", "Method"])
        if "MaxNumSentences" in opts:
            max_sent = pos_int("extractSummary",
                               opts["MaxNumSentences"],
                               "MaxNumSentences")
        if "NumSentences" in opts:
            max_sent = pos_int("extractSummary",
                               opts["NumSentences"],
                               "NumSentences")
        if "Method" in opts:
            text_opt("extractSummary", opts["Method"],
                     "Method", ["textrank"])
        if is_docs(a[0]):
            docs = docs_of("extractSummary", a[0])
            if len(docs) == 1:
                sents = split_sentences_text(
                    " ".join(docs[0]))
                units = [s.split() for s in sents]
                labels = sents
            else:
                units = docs
                labels = [" ".join(d) for d in docs]
        else:
            text = " ".join(texts_of("extractSummary", a[0]))
            labels = split_sentences_text(text)
            units = [s.split() for s in labels]
        if not units:
            return str_col([])
        vocab = []
        for d in units:
            for w in d:
                if w not in vocab:
                    vocab.append(w)
        scores = textrank_of_counts(
            counts_of(units, vocab)).ravel()
        order = sorted(range(len(units)),
                       key=lambda i: (-scores[i], i))
        keep = sorted(order[:max_sent])
        return str_col([labels[i] for i in keep])

    def b_replace_ngrams(it, a):
        need("replaceNgrams", a, 3, 3)
        docs = docs_of("replaceNgrams", a[0])
        old_v = a[1]
        if isinstance(old_v, StringArray):
            olds = [tuple(x for x in row if x != "")
                    for row in old_v.data] \
                if old_v.shape[0] > 1 else \
                [tuple(x for x in old_v.data[0] if x != "")]
        elif isinstance(old_v, CellArray):
            olds = [tuple(texts_of("replaceNgrams", old_v))]
        else:
            olds = [(text_opt("replaceNgrams", old_v,
                              "oldNgrams"),)]
        news = texts_of("replaceNgrams", a[2], "newWords")
        if len(news) == 1 and len(olds) > 1:
            news = news * len(olds)
        if len(news) != len(olds):
            err("replaceNgrams",
                "oldNgrams و newWords هم‌شمارند")
        mapping = dict(zip(olds, news))
        out = []
        for d in docs:
            row, i = [], 0
            while i < len(d):
                hit = None
                for old in sorted(mapping, key=len,
                                  reverse=True):
                    if tuple(d[i:i + len(old)]) == old:
                        hit = old
                        break
                if hit is not None:
                    row.append(mapping[hit])
                    i += len(hit)
                else:
                    row.append(d[i])
                    i += 1
            out.append(row)
        return make_docs(out)

    def word_count_rows(name, v):
        vocab, C = doc_counts(name, v)
        tot = C.sum(axis=0)
        idx = sorted(range(len(vocab)),
                     key=lambda j: (-tot[j], j))
        return [(vocab[j], float(tot[j])) for j in idx]

    def b_word_cloud_counts(it, a):
        need("wordCloudCounts", a, 1, 1)
        rows = word_count_rows("wordCloudCounts", a[0])
        tbl = TableArray(
            ["Word", "Count"],
            [str_col([r[0] for r in rows]),
             np.array([[r[1]] for r in rows]).reshape(-1, 1)
             if rows else np.zeros((0, 1))])
        return multi_out(it, [tbl, str_col(
            [r[0] for r in rows]),
            np.array([[r[1]] for r in rows]).reshape(-1, 1)
            if rows else np.zeros((0, 1))])

    def b_wordcloud(it, a):
        need("wordcloud", a, 1)
        rest = list(a[1:])
        topic = None
        if rest and text_of(rest[0]) is None and not isinstance(
                rest[0], (CellArray, StructArray,
                          StringArray)):
            topic = pos_int("wordcloud", rest[0], "topicIdx")
            rest = rest[1:]
        opts = name_value("wordcloud", rest,
                          ["MaxDisplayWords", "Title"])
        maxw = pos_int("wordcloud", opts["MaxDisplayWords"],
                       "MaxDisplayWords") \
            if "MaxDisplayWords" in opts else 100
        v = a[0]
        if topic is not None:
            if not (isinstance(v, StructArray)
                    and "TopicWordProbabilities" in v.fields):
                err("wordcloud",
                    "topicIdx فقط با ldaModel است")
            d = v.data[0][0]
            vocab = list(d["Vocabulary"].data[0]) \
                if d["Vocabulary"].data else []
            P = np.asarray(d["TopicWordProbabilities"],
                           float)
            if topic > P.shape[1]:
                err("wordcloud", "topicIdx بیرون از مدل است")
            rows = sorted(
                [(vocab[j], float(P[j, topic - 1]))
                 for j in range(len(vocab))],
                key=lambda r: -r[1])[:maxw]
        else:
            rows = word_count_rows("wordcloud", v)[:maxw]
        return struct_of({
            "Word": str_col([r[0] for r in rows]),
            "Count": np.array([[r[1]] for r in rows])
            .reshape(-1, 1) if rows else np.zeros((0, 1))})

    def b_textscatter(it, a):
        need("textscatter", a, 1, 1)
        vocab, C = doc_counts("textscatter", a[0])
        if C.size == 0 or len(vocab) == 0:
            return struct_of({
                "Word": str_col([]),
                "X": np.zeros((0, 1)),
                "Y": np.zeros((0, 1))})
        A = tf_of(C, "raw") * idf_of(C, "normal", 0.25)
        try:
            _, _, Vt = np.linalg.svd(A, full_matrices=False)
        except np.linalg.LinAlgError:
            err("textscatter", "SVD همگرا نشد")
        coords = np.zeros((len(vocab), 2))
        for k in range(min(2, Vt.shape[0])):
            coords[:, k] = Vt[k]
        return struct_of({
            "Word": str_col(vocab),
            "X": coords[:, [0]],
            "Y": coords[:, [1]]})

    def b_edit_distance_searcher(it, a):
        need("editDistanceSearcher", a, 1, 1)
        words = texts_of("editDistanceSearcher", a[0],
                         "dictionary")
        if not words:
            err("editDistanceSearcher",
                "dictionary تهی نیست")
        return struct_of({
            "Vocabulary": str_row(words),
            "NumWords": np.array([[float(len(words))]])})

    # ---------- models: LDA / LSA / embedding ----------

    def counts_input(name, v):
        if is_any_bag(v) or is_docs(v):
            return doc_counts(name, v)
        if text_of(v) is None and not isinstance(
                v, (CellArray, StructArray, StringArray)):
            C = np.asarray(as_array(v), float)
            if C.ndim != 2 or np.any(C < 0):
                err(name, "counts ماتریس نامنفی دوبعدی است")
            return [str(j + 1) for j in range(C.shape[1])], C
        err(name, "ورودی مدل bag یا سند یا counts است")

    def b_lda_model(it, a):
        need("ldaModel", a, 0, 0)
        return struct_of({
            "NumTopics": np.array([[0.0]]),
            "WordConcentration": np.array([[1.0]]),
            "TopicConcentration": np.array([[1.0]]),
            "CorpusTopicProbabilities": np.zeros((1, 0)),
            "DocumentTopicProbabilities": np.zeros((0, 0)),
            "TopicWordProbabilities": np.zeros((0, 0)),
            "Vocabulary": str_row([]),
            "TopicOrder": "initial-fit-probability",
            "FitInfo": struct_of({
                "Solver": "cgs",
                "NumIterations": np.array([[0.0]])})})

    def b_fitlda(it, a):
        need("fitlda", a, 2)
        vocab, C = counts_input("fitlda", a[0])
        K = pos_int("fitlda", a[1], "numTopics")
        opts = name_value(
            "fitlda", list(a[2:]),
            ["Solver", "Verbose", "TopicConcentration",
             "WordConcentration", "NumIterations",
             "InitialTopicConcentration",
             "FitTopicConcentration"])
        solver = text_opt("fitlda", opts["Solver"],
                          "Solver", ["cgs", "savb"]).lower() \
            if "Solver" in opts else "cgs"
        if solver != "cgs":
            err("fitlda", "Solver savb ساخته نشده است؛ "
                          "cgs هست")
        alpha_total = scalar(
            "fitlda", opts.get("TopicConcentration",
                               opts.get(
                                   "InitialTopicConcentration",
                                   np.array([[1.0]]))),
            "TopicConcentration")
        beta_total = scalar(
            "fitlda", opts.get("WordConcentration",
                               np.array([[1.0]])),
            "WordConcentration")
        if alpha_total <= 0 or beta_total < 0:
            err("fitlda",
                "TopicConcentration مثبت و "
                "WordConcentration نامنفی است")
        iters = pos_int("fitlda", opts["NumIterations"],
                        "NumIterations") \
            if "NumIterations" in opts else 200
        D, V = C.shape
        if D == 0 or V == 0:
            err("fitlda", "counts تهی نیست")
        alpha = alpha_total / K
        beta = beta_total / V if V else 0.0
        rng = np.random.RandomState(0)
        # expand counts to tokens (capped for safety)
        tokens = []
        for i in range(D):
            row = []
            for j in range(V):
                row.extend([j] * int(round(C[i, j])))
            tokens.append(row)
        if sum(len(r) for r in tokens) > 200000:
            err("fitlda", "counts برای Gibbs خانه بزرگ است")
        z = [[int(rng.randint(K)) for _ in row]
             for row in tokens]
        n_dk = np.zeros((D, K))
        n_kw = np.zeros((K, V))
        n_k = np.zeros(K)
        for i, row in enumerate(tokens):
            for w, t in zip(row, z[i]):
                n_dk[i, t] += 1
                n_kw[t, w] += 1
                n_k[t] += 1
        for _ in range(iters):
            for i, row in enumerate(tokens):
                for s, w in enumerate(row):
                    t = z[i][s]
                    n_dk[i, t] -= 1
                    n_kw[t, w] -= 1
                    n_k[t] -= 1
                    p = (n_dk[i] + alpha) * \
                        (n_kw[:, w] + beta) / \
                        (n_k + V * beta)
                    total = p.sum()
                    if total <= 0 or not np.isfinite(total):
                        p = np.ones(K) / K
                    else:
                        p = p / total
                    t = int(rng.choice(K, p=p))
                    z[i][s] = t
                    n_dk[i, t] += 1
                    n_kw[t, w] += 1
                    n_k[t] += 1
        doc_topic = (n_dk + alpha)
        doc_topic = doc_topic / doc_topic.sum(
            axis=1, keepdims=True)
        topic_word = (n_kw + beta).T
        topic_word = topic_word / topic_word.sum(
            axis=0, keepdims=True)
        corpus = doc_topic.mean(axis=0, keepdims=True) \
            if D else np.zeros((1, K))
        return struct_of({
            "NumTopics": np.array([[float(K)]]),
            "WordConcentration": np.array([[beta_total]]),
            "TopicConcentration": np.array([[alpha_total]]),
            "CorpusTopicProbabilities": corpus,
            "DocumentTopicProbabilities": doc_topic,
            "TopicWordProbabilities": topic_word,
            "Vocabulary": str_row(vocab),
            "TopicOrder": "initial-fit-probability",
            "FitInfo": struct_of({
                "Solver": "cgs",
                "NumIterations": np.array(
                    [[float(iters)]])})})

    def b_fitlsa(it, a):
        need("fitlsa", a, 2)
        vocab, C = counts_input("fitlsa", a[0])
        K = pos_int("fitlsa", a[1], "numComponents")
        opts = name_value("fitlsa", list(a[2:]),
                          ["FeatureStrengthExponent",
                           "Verbose"])
        exponent = scalar(
            "fitlsa",
            opts.get("FeatureStrengthExponent",
                     np.array([[2.0]])),
            "FeatureStrengthExponent")
        if C.size == 0:
            err("fitlsa", "counts تهی نیست")
        K = min(K, min(C.shape))
        try:
            U, S, Vt = np.linalg.svd(C, full_matrices=False)
        except np.linalg.LinAlgError:
            err("fitlsa", "SVD همگرا نشد")
        return struct_of({
            "NumComponents": np.array([[float(K)]]),
            "ComponentWeights": S[:K].reshape(1, -1),
            "DocumentScores": U[:, :K] * S[:K],
            "WordScores": Vt[:K].T,
            "Vocabulary": str_row(vocab),
            "FeatureStrengthExponent": np.array(
                [[exponent]])})

    def embedding_struct(vocab, vectors):
        vectors = np.asarray(vectors, float)
        if vectors.ndim != 2:
            vectors = vectors.reshape(len(vocab), -1)
        return struct_of({
            "Dimension": np.array(
                [[float(vectors.shape[1])]]),
            "Vocabulary": str_row(vocab),
            "Vectors": vectors})

    def b_word_embedding(it, a):
        need("wordEmbedding", a, 0, 0)
        return embedding_struct([], np.zeros((0, 0)))

    def b_train_word_embedding(it, a):
        need("trainWordEmbedding", a, 1)
        opts = name_value(
            "trainWordEmbedding", list(a[1:]),
            ["Dimension", "Window", "Model", "MinCount",
             "NumEpochs", "Verbose", "DiscardFactor",
             "LossFunction", "NumNegativeSamples",
             "NGramRange", "InitialLearnRate", "UpdateRate"])
        dim = pos_int("trainWordEmbedding",
                      opts["Dimension"], "Dimension") \
            if "Dimension" in opts else 100
        window = pos_int("trainWordEmbedding",
                         opts["Window"], "Window") \
            if "Window" in opts else 5
        min_count = pos_int("trainWordEmbedding",
                            opts["MinCount"], "MinCount") \
            if "MinCount" in opts else 5
        if "Model" in opts:
            text_opt("trainWordEmbedding", opts["Model"],
                     "Model", ["skipgram", "cbow"])
        if is_docs(a[0]):
            docs = docs_of("trainWordEmbedding", a[0])
        else:
            path = text_opt("trainWordEmbedding", a[0],
                            "filename")
            if not os.path.isfile(path):
                err("trainWordEmbedding",
                    f"فایل {path!r} یافت نشد")
            with open(path, encoding="utf-8",
                      errors="replace") as fh:
                docs = [line.split() for line in fh
                        if line.strip()]
        freq = Counter(w for d in docs for w in d)
        vocab = [w for w in dict.fromkeys(
            w for d in docs for w in d)
            if freq[w] >= min_count]
        if not vocab:
            err("trainWordEmbedding",
                "هیچ واژه‌ای به MinCount نرسید")
        idx = {w: j for j, w in enumerate(vocab)}
        V = len(vocab)
        co = np.zeros((V, V))
        for d in docs:
            ids = [idx[w] for w in d if w in idx]
            for s, i in enumerate(ids):
                for j in ids[max(0, s - window):
                             s + window + 1]:
                    if j != i:
                        co[i, j] += 1
        total = co.sum()
        if total == 0:
            vectors = np.zeros((V, min(dim, V)))
        else:
            pmi = np.log(np.maximum(
                co * total / np.maximum(
                    np.outer(co.sum(axis=1),
                             co.sum(axis=0)), 1e-12),
                1e-12))
            ppmi = np.maximum(pmi, 0.0)
            try:
                U, S, _ = np.linalg.svd(ppmi,
                                        full_matrices=False)
            except np.linalg.LinAlgError:
                err("trainWordEmbedding", "SVD همگرا نشد")
            k = min(dim, U.shape[1])
            vectors = U[:, :k] * np.sqrt(S[:k])
            if k < dim:
                vectors = np.hstack(
                    [vectors, np.zeros((V, dim - k))])
        return embedding_struct(vocab, vectors)

    def b_read_word_embedding(it, a):
        need("readWordEmbedding", a, 1, 1)
        path = text_opt("readWordEmbedding", a[0],
                        "filename")
        if not os.path.isfile(path):
            err("readWordEmbedding",
                f"فایل {path!r} یافت نشد")
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                names = [n for n in zf.namelist()
                         if not n.endswith("/")]
                if not names:
                    err("readWordEmbedding",
                        "zip تهی است")
                raw = zf.read(names[0]).decode(
                    "utf-8", "replace")
        else:
            with open(path, encoding="utf-8",
                      errors="replace") as fh:
                raw = fh.read()
        vocab, rows = [], []
        for line in raw.splitlines():
            parts = line.strip().split()
            if len(parts) < 2:
                continue
            try:
                vals = [float(x) for x in parts[1:]]
            except ValueError:
                continue
            if len(parts) == 2 and not vocab and \
                    float(parts[0]).is_integer():
                continue  # word2vec header
            vocab.append(parts[0])
            rows.append(vals)
        if not vocab:
            err("readWordEmbedding",
                "قالب word2vec یا GloVe یافت نشد")
        width = len(rows[0])
        if any(len(r) != width for r in rows):
            err("readWordEmbedding",
                "بعد بردارها یکسان نیست")
        return embedding_struct(vocab, np.array(rows))

    def b_extract_file_text(it, a):
        need("extractFileText", a, 1)
        opts = name_value("extractFileText", list(a[1:]),
                          ["Pages", "Encoding"])
        path = text_opt("extractFileText", a[0], "filename")
        if not os.path.isfile(path):
            err("extractFileText", f"فایل {path!r} یافت نشد")
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            err("extractFileText",
                "PDF ساخته نشده است؛ متن یا HTML یا DOCX "
                "به کار ببر")
        if ext == ".docx":
            try:
                with zipfile.ZipFile(path) as zf:
                    xml = zf.read(
                        "word/document.xml").decode(
                        "utf-8", "replace")
            except Exception:
                err("extractFileText",
                    "DOCX خوانده نشد")
            xml = re.sub(r"</w:p>", "\n", xml)
            return _html.unescape(
                re.sub(r"<[^>]+>", "", xml)).strip()
        with open(path, encoding="utf-8",
                  errors="replace") as fh:
            raw = fh.read()
        if ext in (".html", ".htm"):
            raw = re.sub(r"(?is)<(script|style)[^>]*>.*?"
                         r"</\1>", " ", raw)
            raw = re.sub(r"<[^>]+>", " ", raw)
            raw = _html.unescape(raw)
            raw = re.sub(r"[ \t]+", " ", raw)
            raw = re.sub(r"\n\s*\n+", "\n", raw)
            return raw.strip()
        return raw

    class _TreeParser(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.root = {"tag": "#document", "children": [],
                         "text": []}
            self.stack = [self.root]

        def handle_starttag(self, tag, attrs):
            node = {"tag": tag, "children": [], "text": []}
            self.stack[-1]["children"].append(node)
            if tag not in ("br", "img", "hr", "meta",
                           "link", "input"):
                self.stack.append(node)

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, 0, -1):
                if self.stack[i]["tag"] == tag:
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            if data.strip():
                self.stack[-1]["text"].append(data.strip())

    def tree_struct(node):
        return struct_of({
            "Tag": node["tag"],
            "Text": " ".join(node["text"]),
            "Children": CellArray(
                [[tree_struct(c)] for c in node["children"]])
            if node["children"] else CellArray([[]])})

    def b_html_tree(it, a):
        need("htmlTree", a, 1, 1)
        v = a[0]
        if isinstance(v, StructArray):
            err("htmlTree", "ورودی متن HTML است")
        text = text_opt("htmlTree", v, "html")
        if os.path.isfile(text):
            with open(text, encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
        parser = _TreeParser()
        parser.feed(text)
        root = parser.root
        if len(root["children"]) == 1:
            root = root["children"][0]
        return tree_struct(root)

    def b_topkwords(it, a):
        if a and isinstance(a[0], StructArray) \
                and "TopicWordProbabilities" in a[0].fields:
            need("topkwords", a, 1)
            k = 5
            rest = list(a[1:])
            if rest and text_of(rest[0]) is None and not \
                    isinstance(rest[0], (CellArray,
                                         StructArray,
                                         StringArray)):
                k = pos_int("topkwords", rest[0], "k")
                rest = rest[1:]
            topic = 1
            if rest and text_of(rest[0]) is None and not \
                    isinstance(rest[0], (CellArray,
                                         StructArray,
                                         StringArray)):
                topic = pos_int("topkwords", rest[0],
                                "topicIdx")
                rest = rest[1:]
            if rest:
                err("topkwords", "ورودی اضافه است")
            d = a[0].data[0][0]
            vocab = list(d["Vocabulary"].data[0]) \
                if d["Vocabulary"].data else []
            P = np.asarray(d["TopicWordProbabilities"],
                           float)
            if P.size == 0 or topic > P.shape[1]:
                err("topkwords", "topicIdx بیرون از مدل است")
            idx = sorted(range(len(vocab)),
                         key=lambda j: (-P[j, topic - 1],
                                        j))[:k]
            return TableArray(
                ["Word", "Probability"],
                [str_col([vocab[j] for j in idx]),
                 np.array([[P[j, topic - 1]] for j in idx])
                 .reshape(-1, 1) if idx
                 else np.zeros((0, 1))])
        return ORIG["topkwords"](it, a)

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    def add_override(nm, fn, note, arity):
        add(nm, fn, ORIG_HELP[nm] + "\n" + note, arity)

    add_override(
        "tfidf", b_tfidf,
        "روی bagOfWords و bagOfNgrams: M = tfidf(bag) و "
        "tfidf(bag,documents) با TFWeight و IDFWeight و "
        "IDFCorrection و Normalized و DocumentsIn؛ خروجی "
        "sparse است و IDF پیش‌فرض normal یعنی log(N/NT).\n"
        "نمونهٔ سند: M = tfidf(bagOfWords(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"])))", (-1, 3))
    add_override(
        "encode", b_encode,
        "روی مدل bag: X = encode(bag,documents) ماتریس "
        "sparse شمارش واژه یا n-gram در واژگان مدل است.\n"
        "نمونهٔ سند: X = encode(bagOfWords(tokenizedDocument("
        "\"cat dog\")),tokenizedDocument(\"cat fish\"))",
        (-5, 2))
    add_override(
        "lower", b_lower,
        "روی tokenizedDocument همهٔ توکن‌ها را کوچک "
        "می‌کند.\nنمونهٔ سند: d = lower(tokenizedDocument("
        "\"Cat Dog\"))", (1, 1))
    add_override(
        "upper", b_upper,
        "روی tokenizedDocument همهٔ توکن‌ها را بزرگ "
        "می‌کند.\nنمونهٔ سند: d = upper(tokenizedDocument("
        "\"cat dog\"))", (1, 1))
    add_override(
        "string", b_string,
        "روی tokenizedDocument هر سند را با فاصلهٔ میان "
        "توکن‌ها رشته می‌کند (بردار ستونی).\n"
        "نمونهٔ سند: s = string(tokenizedDocument(\"cat dog\"))",
        (1, 1))
    add_override(
        "join", b_join,
        "دو مدل bagOfWords یا bagOfNgrams را با واژگان "
        "اجتماع و سندهای پی‌درپی یکی می‌کند.\n"
        "نمونهٔ سند: b = join(bagOfWords(tokenizedDocument("
        "\"cat\")),bagOfWords(tokenizedDocument(\"dog\")))",
        (-1, 2))
    add_override(
        "normalizeWords", b_normalize,
        "گزینهٔ Style با lemma واژهٔ انگلیسی را به صورت "
        "فرهنگی می‌برد (خروجی کوچک است و واژهٔ ناشناخته "
        "دست‌نخورده می‌ماند)؛ با addPartOfSpeechDetails "
        "دقیق‌تر است.\n"
        "نمونهٔ سند: w = normalizeWords(\"running\",'Style',"
        "'lemma')", (-1, 1))
    add_override(
        "tokenDetails", b_token_details,
        "جدول Token و DocumentNumber و LineNumber و Type "
        "و Language؛ SentenceNumber و PartOfSpeech و "
        "Entity و Lemma با add*Details افزوده می‌شوند.\n"
        "نمونهٔ سند: td = tokenDetails(tokenizedDocument("
        "\"the cat\"))", (1, 1))
    add_override(
        "splitSentences", b_split_sentences,
        "شکستن متن به جمله با جدول abbreviations و چهار "
        "Usage مستند؛ Dr. Smith یک جمله است. گزینهٔ "
        "Abbreviations و Language دارد.\n"
        "نمونهٔ سند: s = splitSentences(\"Dr. Smith came. "
        "He left.\")", (1, 1))
    add_override(
        "cosineSimilarity", b_cosine,
        "خروجی sparse است؛ full آن ماتریس کامل است.\n"
        "نمونهٔ سند: s = cosineSimilarity(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (-1, 1))
    add_override(
        "bm25Similarity", b_bm25,
        "خروجی sparse است؛ full آن ماتریس کامل است.\n"
        "نمونهٔ سند: s = bm25Similarity(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (-1, 1))
    add_override(
        "topkwords", b_topkwords,
        "روی ldaModel: tbl = topkwords(mdl,k,topicIdx) "
        "جدول Word و Probability است.\n"
        "نمونهٔ سند: t = topkwords(fitlda(bagOfWords("
        "tokenizedDocument([\"cat dog\";\"fish bird\"])),"
        "2),2,1)", (-1, 1))

    add("context", b_context,
        "T = context(documents,word)\n"
        "جدول Context و Document و Word برای هر رخداد "
        "واژه یا n-gram؛ contextLength پیش‌فرض 5 توکن هر "
        "سو و گزینهٔ CaseSensitive پیش‌فرض true است.\n"
        "مثال: T = context(tokenizedDocument("
        "\"the cat sat\"),\"cat\")", (-1, 1))
    add("docfun", b_docfun,
        "documents = docfun(func,documents)\n"
        "تابع دستگیره‌ای را روی هر واژهٔ سندها اجرا "
        "می‌کند؛ خروجی هر فراخوان رشته است.\n"
        "مثال: d = docfun(@(w) upper(w),"
        "tokenizedDocument(\"cat dog\"))", (2, 1))
    add("correctSpelling", b_correct_spelling,
        "[documents,unknownWords] = correctSpelling("
        "documents)\n"
        "اصلاح املای واژه‌ها با فاصلهٔ ویرایش از فرهنگ "
        "خانه؛ گزینه‌های KnownWords و ExtensionDictionary "
        "و Language (فقط en). واژهٔ بی‌پیشنهاد در "
        "unknownWords می‌آید.\n"
        "مثال: d = correctSpelling(tokenizedDocument("
        "\"a documnent\"))", (-1, 2))
    add("addSentenceDetails", b_add_sentence,
        "documents = addSentenceDetails(documents)\n"
        "شمارهٔ جملهٔ هر توکن را می‌افزاید تا tokenDetails "
        "ستون SentenceNumber داشته باشد؛ گزینه‌های "
        "Abbreviations و DiscardKnownValues.\n"
        "مثال: d = addSentenceDetails(tokenizedDocument("
        "\"One. Two.\"))", (-1, 1))
    add("addTypeDetails", b_add_type,
        "documents = addTypeDetails(documents)\n"
        "نوع هر توکن را تشخیص می‌دهد تا tokenDetails ستون "
        "Type داشته باشد.\n"
        "مثال: d = addTypeDetails(tokenizedDocument("
        "\"the cat\"))", (-1, 1))
    add("addPartOfSpeechDetails", b_add_pos,
        "documents = addPartOfSpeechDetails(documents)\n"
        "برچسب نقش دستوری قاعده‌محور هر توکن و شمارهٔ جمله "
        "را می‌افزاید تا tokenDetails ستون PartOfSpeech "
        "داشته باشد.\n"
        "مثال: d = addPartOfSpeechDetails("
        "tokenizedDocument(\"The cat sat.\"))", (-1, 1))
    add("addEntityDetails", b_add_entity,
        "documents = addEntityDetails(documents)\n"
        "توکن بزرگ‌نویس میان جمله را person و جز آن را O "
        "برچسب می‌زند (قرارداد پین‌شدهٔ خانه) تا "
        "tokenDetails ستون Entity داشته باشد.\n"
        "مثال: d = addEntityDetails(tokenizedDocument("
        "\"I saw Smith.\"))", (-1, 1))
    add("addLemmaDetails", b_add_lemma,
        "documents = addLemmaDetails(documents)\n"
        "صورت فرهنگی هر توکن را می‌افزاید تا tokenDetails "
        "ستون Lemma داشته باشد.\n"
        "مثال: d = addLemmaDetails(tokenizedDocument("
        "\"the floors\"))", (-1, 1))
    add("addLanguageDetails", b_add_language,
        "documents = addLanguageDetails(documents)\n"
        "شناسهٔ زبان هر توکن را می‌افزاید؛ خانه فقط en "
        "دارد.\n"
        "مثال: d = addLanguageDetails(tokenizedDocument("
        "\"the cat\"))", (-1, 1))
    add("abbreviations", b_abbreviations,
        "tbl = abbreviations\n"
        "جدول Abbreviation و Usage اختصارهای رایج "
        "(زیرمجموعهٔ خانه)؛ Language برابر ja و ko جدول "
        "تهی و de فهرست آلمانی می‌دهد.\n"
        "مثال: tbl = abbreviations()", (-1, 1))
    add("topLevelDomains", b_top_level_domains,
        "domains = topLevelDomains\n"
        "فهرست دامنه‌های سطح بالای رایج (زیرمجموعهٔ "
        "خانه)، بردار رشتهٔ سطری.\n"
        "مثال: d = topLevelDomains()", (0, 1))
    add("corpusLanguage", b_corpus_language,
        "language = corpusLanguage(text)\n"
        "زبان متن یا سند را از خط و واژه‌های تابعی "
        "تشخیص می‌دهد: en یا de یا ja یا ko.\n"
        "مثال: l = corpusLanguage(\"the cat and the dog\")",
        (1, 1))
    add("bleuEvaluationScore", b_bleu,
        "score = bleuEvaluationScore(candidate,references)\n"
        "امتیاز BLEU با دقت اصلاح‌شدهٔ n-gram و جریمهٔ "
        "کوتاهی؛ NgramWeights پیش‌فرض چهار وزن 0.25 است "
        "و سند کوتاه‌تر از آن صفر می‌گیرد.\n"
        "مثال: s = bleuEvaluationScore(tokenizedDocument("
        "\"the cat sat down\"),tokenizedDocument("
        "\"the cat sat down\"))", (-1, 1))
    add("rougeEvaluationScore", b_rouge,
        "score = rougeEvaluationScore(candidate,references)\n"
        "امتیاز ROUGE-N (یادآوری هم‌پوشانی n-gram، بیشینه "
        "روی مرجع‌ها)؛ NgramLength پیش‌فرض 1 است و روش‌های "
        "دیگر ساخته نشده‌اند.\n"
        "مثال: s = rougeEvaluationScore(tokenizedDocument("
        "\"the fast brown fox\"),tokenizedDocument("
        "\"the quick brown fox\"))", (-1, 1))
    add("rakeKeywords", b_rake,
        "tbl = rakeKeywords(documents)\n"
        "کلیدواژه‌های RAKE با جدول Keyword و "
        "DocumentNumber و Score؛ گزینهٔ MaxNumKeywords.\n"
        "مثال: t = rakeKeywords(tokenizedDocument("
        "\"the red fox jumps over the lazy dog\"))",
        (-1, 1))
    add("extractSummary", b_extract_summary,
        "summary = extractSummary(documents)\n"
        "مهم‌ترین جمله‌ها را با TextRank برمی‌گزیند و "
        "بردار رشتهٔ ستونی به ترتیب اصلی می‌دهد؛ گزینهٔ "
        "MaxNumSentences پیش‌فرض 3 است.\n"
        "مثال: s = extractSummary(tokenizedDocument("
        "[\"cats sleep\";\"dogs bark\";\"cats and dogs\"]))",
        (-1, 1))
    add("textrankScores", b_textrank_scores,
        "scores = textrankScores(documents)\n"
        "امتیاز TextRank هر سند از شباهت کسینوسی tf-idf "
        "و PageRank با میرایی 0.85؛ بردار ستونی است و "
        "مدل bag نیز می‌گیرد.\n"
        "مثال: s = textrankScores(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (1, 1))
    add("ldaModel", b_lda_model,
        "mdl = ldaModel\n"
        "مدل LDA تهی با میدان‌های مستند؛ مدل برازش‌شده با "
        "fitlda ساخته می‌شود.\n"
        "مثال: mdl = ldaModel()", (0, 1))
    add("fitlda", b_fitlda,
        "mdl = fitlda(bag,numTopics)\n"
        "مدل LDA با Gibbs فروریختهٔ قطعی خانه؛ میدان‌های "
        "NumTopics و CorpusTopicProbabilities و "
        "DocumentTopicProbabilities و "
        "TopicWordProbabilities و Vocabulary. Solver فقط "
        "cgs است.\n"
        "مثال: mdl = fitlda(bagOfWords(tokenizedDocument("
        "[\"cat dog\";\"fish bird\"])),2)", (-1, 1))
    add("fitlsa", b_fitlsa,
        "mdl = fitlsa(bag,numComponents)\n"
        "مدل LSA با SVD شمارش‌ها؛ میدان‌های NumComponents "
        "و ComponentWeights و DocumentScores و "
        "WordScores و Vocabulary.\n"
        "مثال: mdl = fitlsa(bagOfWords(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"])),2)", (-1, 1))
    add("trainWordEmbedding", b_train_word_embedding,
        "emb = trainWordEmbedding(documents)\n"
        "تعبیهٔ واژه از هم‌رخدادی PPMI و SVD (قرارداد "
        "پین‌شده، نه skip-gram عصبی)؛ Dimension پیش‌فرض "
        "100 و MinCount پیش‌فرض 5 و Window پیش‌فرض 5. "
        "نام فایل متنی نیز می‌گیرد.\n"
        "مثال: emb = trainWordEmbedding(tokenizedDocument("
        "[\"cat dog cat\";\"dog fish dog\"]),'Dimension',2,"
        "'MinCount',1)", (-1, 1))
    add("readWordEmbedding", b_read_word_embedding,
        "emb = readWordEmbedding(filename)\n"
        "تعبیهٔ word2vec یا GloVe متنی (یا zip آن) را "
        "می‌خواند؛ میدان‌های Dimension و Vocabulary و "
        "Vectors.\n"
        "مثال: f = tempname; fid = fopen(f,'w'); "
        "fprintf(fid,'cat 1 0\\n'); fclose(fid); "
        "emb = readWordEmbedding(f)", (1, 1))
    add("wordEmbedding", b_word_embedding,
        "emb = wordEmbedding\n"
        "مدل تعبیهٔ تهی با Dimension و Vocabulary و "
        "Vectors؛ مدل واقعی با trainWordEmbedding یا "
        "readWordEmbedding ساخته می‌شود.\n"
        "مثال: emb = wordEmbedding()", (0, 1))
    add("extractFileText", b_extract_file_text,
        "str = extractFileText(filename)\n"
        "متن فایل ساده و HTML و DOCX را می‌خواند؛ PDF "
        "ساخته نشده و خطای نام‌دار است.\n"
        "مثال: s = extractFileText('demo.m')", (-1, 1))
    add("htmlTree", b_html_tree,
        "tree = htmlTree(html)\n"
        "درخت HTML با میدان‌های Tag و Text و Children "
        "(قرارداد پین‌شدهٔ خانه)؛ نام فایل نیز می‌گیرد.\n"
        "مثال: t = htmlTree('<html><body><p>hi</p>"
        "</body></html>')", (1, 1))
    add("wordcloud", b_wordcloud,
        "cloud = wordcloud(bag)\n"
        "دادهٔ ابر واژه (Word و Count نزولی) را "
        "برمی‌گرداند و پنجره نمی‌گشاید؛ صورت "
        "wordcloud(mdl,topicIdx) برای LDA و گزینهٔ "
        "MaxDisplayWords دارد.\n"
        "مثال: c = wordcloud(bagOfWords(tokenizedDocument("
        "\"cat dog cat\")))", (-1, 1))
    add("textscatter", b_textscatter,
        "pts = textscatter(documents)\n"
        "مختصات دوبعدی SVD واژه‌ها (Word و X و Y) را "
        "برمی‌گرداند و پنجره نمی‌گشاید.\n"
        "مثال: p = textscatter(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (1, 1))
    add("editDistanceSearcher", b_edit_distance_searcher,
        "searcher = editDistanceSearcher(dictionary)\n"
        "جست‌وجوگر فاصلهٔ ویرایش روی فرهنگ واژه‌ها با "
        "میدان‌های Vocabulary و NumWords.\n"
        "مثال: s = editDistanceSearcher([\"cat\" \"dog\"])",
        (1, 1))
    add("replaceNgrams", b_replace_ngrams,
        "documents = replaceNgrams(documents,oldNgrams,"
        "newWords)\n"
        "هر رخداد n-gram قدیمی (هر سطر یک n-gram) را با "
        "واژهٔ تازه جایگزین می‌کند.\n"
        "مثال: d = replaceNgrams(tokenizedDocument("
        "\"new york city\"),[\"new\" \"york\"],\"nyc\")",
        (3, 1))
    add("wordCloudCounts", b_word_cloud_counts,
        "tbl = wordCloudCounts(bag)\n"
        "جدول Word و Count نزولی برای ابر واژه؛ سند و "
        "مدل n-gram نیز می‌گیرد.\n"
        "مثال: t = wordCloudCounts(bagOfWords("
        "tokenizedDocument(\"cat dog cat\")))", (1, 3))
    return S
