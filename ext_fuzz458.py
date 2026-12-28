"""گام ۴۵۸ — هستهٔ Text Analytics Toolbox که در خانه نبود.

شاهد (fuzz_458.py، سه بذر 458458 و 2718 و 42): فازینگ
دیفرانسیلی در برابر قراردادهای مستند MathWorks و الگوریتم‌های
منتشرشده‌ای که بر آن‌ها استوارند و مستقل در اسکریپت فازر
پیاده شده‌اند: توکن‌سازی با الگوهای پیچیدهٔ مستند (هشتگ و
منشن و نشانی وب و ایمیل و ایموجی متنی) و مثال‌های مستند
tokenizedDocument با 11 و 24 توکن، شمارش bagOfWords و
bagOfNgrams با واژگان به ترتیب نخستین‌دید (مثال سونت‌های
مستند)، tf-idf با IDF مستند normal یعنی log(N/NT) و مثال
عددی سونت‌ها، شباهت کسینوسی، BM25 و BM25+ با فرمول‌های
IDFWeight مستند، جفت‌های مثال منتشرشدهٔ الگوریتم Porter
(1980) برای normalizeWords، و فاصلهٔ Levenshtein برای
editDistance. پیش از این گام هر ۳۲ نام زیر غایب بودند و هر
۱۳٬۵۱۴ عنصر (۲۲۵ کیس) ناهمخوان بود؛ جزئیات و عدد پسین در
fuzz458-fa.md.

نام‌ها: tokenizedDocument و bagOfWords و bagOfNgrams و
addDocument و removeDocument و removeInfrequentWords و
removeInfrequentNgrams و removeNgrams و removeEmptyDocuments
و removeWords و removeShortWords و removeLongWords و
removeStopWords و stopWords و normalizeWords و
erasePunctuation و eraseTags و eraseURLs و
decodeHTMLEntities و topkwords و topkngrams و
cosineSimilarity و bm25Similarity و editDistance و joinWords
و doc2cell و doclength و containsWords و containsNgrams و
tokenDetails و replaceWords و splitSentences.

قراردادهای پین‌شده (MATLAB زنده وارسی نشده است): سند و مدل
ساختارند نه کلاس (class برابر struct می‌گوید و tfidf و
encode و lower روی آن‌ها دیسپچ نمی‌شوند؛ نقص D1 در
fuzz458-fa.md)؛ سند میدان‌های Vocabulary و NumDocuments و
Documents دارد و مدل واژه NumWords و Counts و Vocabulary و
NumDocuments و مدل n-gram میدان‌های Counts و Vocabulary و
Ngrams و NgramLengths و NumNgrams و NumDocuments؛ واژگان و
n-gramها به ترتیب نخستین‌دیدند و گره topk با همان ترتیب
شکسته می‌شود؛ توکن‌ساز ساده‌سازی Unicode است (واژه با
آپاستروف درونی، عدد، نشانهٔ تک‌نویسه‌ای) و زبان فقط en است
و mecab و lemma خطای نام‌دار می‌دهند؛ فهرست stopWords
فهرست انگلیسی خانه است و همانی بیت‌به‌بیت با فهرست MathWorks
وارسی نشده؛ پیش‌فرض‌های BM25 برابر TFScaling=1.2 و
DocumentLengthScaling=0.75 و IDFCorrection=0.25 پین شده‌اند
و هر رخداد واژهٔ پرس‌وجو جداگانه شمرده می‌شود؛ خروجی
شباهت و Counts ماتریس کامل است نه sparse مستند.
"""

import html as _html
import math
import re
import string as _string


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
    cat = "تحلیل متن"

    STOP_WORDS = (
        "i me my myself we our ours ourselves you you're you've "
        "you'll you'd your yours yourself yourselves he him his "
        "himself she she's her hers herself it it's its itself "
        "they them their theirs themselves what which who whom "
        "this that that'll these those am is are was were be "
        "been being have has had having do does did doing a an "
        "the and but if or because as until while of at by for "
        "with about against between into through during before "
        "after above below to from up down in out on off over "
        "under again further then once here there when where "
        "why how all any both each few more most other some "
        "such no nor not only own same so than too very s t can "
        "will just don don't should should've now d ll m o re "
        "ve y ain aren aren't couldn couldn't didn doesn't "
        "hadn hadn't hasn hasn't haven haven't isn isn't ma "
        "mightn mightn't mustn mustn't needn needn't shan "
        "shan't shouldn shouldn't wasn wasn't weren weren't "
        "won won't wouldn wouldn't").split()

    COMPLEX = [
        ("web-address", re.compile(r"https?://[^\s]+")),
        ("email-address", re.compile(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
        ("hashtag", re.compile(r"#[A-Za-z0-9_]+")),
        ("at-mention", re.compile(r"@[A-Za-z0-9_]+")),
        ("emoticon", re.compile(r"[:;=8][-o^']?[)D(Pp/\\|]")),
    ]
    WORD_RE = re.compile(
        r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+(?:\.\d+)?|[^\s]")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def need_args(name, a, lo, hi=None):
        if len(a) < lo or (hi is not None and len(a) > hi):
            err(name, "شمار ورودی نادرست است")

    def struct_of(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def scalar(name, v, what):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, f"{what} عددی اسکالر است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} عددی اسکالر است")
        if a.size != 1 or not np.all(np.isfinite(a)):
            err(name, f"{what} عددی اسکالر متناهی است")
        return float(a.ravel()[0])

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
            for a in allowed:
                if t.lower() == a.lower():
                    return a
            err(name, f"{what} یکی از "
                + " و ".join(allowed) + " است")
        return t

    def str_row(words):
        return StringArray([list(words)])

    def str_col(words):
        return StringArray([[w] for w in words]) \
            if words else StringArray([[]])

    def texts_of(name, v, what="متن"):
        """List of strings from char/string/cellstr, row-major
        for string arrays as stored."""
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

    # ---------- tokeniser ----------

    def tokenize(text, patterns="all", custom=(), regexps=()):
        toks, i, n = [], 0, len(text)
        pats = COMPLEX if patterns == "all" else \
            [p for p in COMPLEX if p[0] in patterns]
        custom = sorted(custom, key=len, reverse=True)
        while i < n:
            if text[i].isspace():
                i += 1
                continue
            hit = None
            for rx in regexps:
                m = rx.match(text, i)
                if m and m.end() > i:
                    hit = m.group(0)
            if hit is None:
                for c in custom:
                    if c and text.startswith(c, i):
                        hit = c
                        break
            if hit is None:
                best = None
                for _nm, rx in pats:
                    m = rx.match(text, i)
                    if m and (best is None
                              or m.end() > best.end()):
                        best = m
                if best is not None:
                    hit = best.group(0)
            if hit is None:
                m = WORD_RE.match(text, i)
                hit = m.group(0)
            toks.append(hit)
            i += len(hit)
        return toks

    def token_type(tok):
        for nm, rx in COMPLEX:
            if rx.fullmatch(tok):
                return nm
        if tok.isalpha():
            return "letters"
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            return "numbers"
        if all(c in _string.punctuation for c in tok):
            return "punctuation"
        return "other"

    # ---------- document / bag structures ----------

    def make_docs(docs):
        vocab = []
        for d in docs:
            for w in d:
                if w not in vocab:
                    vocab.append(w)
        return struct_of({
            "Vocabulary": str_row(vocab),
            "NumDocuments": np.array([[float(len(docs))]]),
            "Documents": CellArray(
                [[str_row(d)] for d in docs]),
        })

    def is_docs(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) \
            and "Documents" in v.fields

    def is_bag(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) \
            and "Counts" in v.fields \
            and "NumWords" in v.fields

    def is_ngram_bag(v):
        return isinstance(v, StructArray) \
            and v.shape == (1, 1) \
            and "Counts" in v.fields \
            and "NumNgrams" in v.fields

    def docs_of(name, v):
        if not is_docs(v):
            err(name, "ورودی tokenizedDocument است")
        cell = v.data[0][0]["Documents"]
        docs = []
        for row in cell.data:
            sa = row[0]
            docs.append(list(sa.data[0]) if sa.data else [])
        return docs

    def parse_docs_input(name, v):
        """tokenizedDocument, or word row = one document, or
        string/cell column of texts tokenised per element."""
        if is_docs(v):
            return docs_of(name, v)
        if isinstance(v, StringArray):
            if v.shape[0] <= 1:
                return [[x for row in v.data for x in row]] \
                    if v.size else [[]]
            return [tokenize(v.data[i][0])
                    for i in range(v.shape[0])]
        if isinstance(v, CellArray):
            if v.shape[0] <= 1:
                return [texts_of(name, v)]
            return [tokenize(t) for t in texts_of(name, v)]
        t = text_of(v)
        if t is not None:
            return [tokenize(t)]
        err(name, "ورودی سند یا واژه‌های یک سند است")

    def vocab_of(docs):
        v = []
        for d in docs:
            for w in d:
                if w not in v:
                    v.append(w)
        return v

    def counts_of(docs, vocab):
        idx = {w: j for j, w in enumerate(vocab)}
        C = np.zeros((len(docs), len(vocab)))
        for i, d in enumerate(docs):
            for w in d:
                if w in idx:
                    C[i, idx[w]] += 1
        return C

    def make_bag(docs, vocab=None):
        if vocab is None:
            vocab = vocab_of(docs)
        return struct_of({
            "NumWords": np.array([[float(len(vocab))]]),
            "Counts": counts_of(docs, vocab),
            "Vocabulary": str_row(vocab),
            "NumDocuments": np.array([[float(len(docs))]]),
        })

    def bag_parts(name, v):
        if is_bag(v):
            d = v.data[0][0]
            vocab = list(d["Vocabulary"].data[0]) \
                if d["Vocabulary"].data else []
            return vocab, np.asarray(d["Counts"], float), \
                int(d["NumDocuments"][0, 0])
        if is_ngram_bag(v):
            d = v.data[0][0]
            grams = [tuple(x for x in row if x != "")
                     for row in d["Ngrams"].data]
            return grams, np.asarray(d["Counts"], float), \
                int(d["NumDocuments"][0, 0])
        err(name, "ورودی bagOfWords یا bagOfNgrams است")

    def ngrams_of(docs, lengths):
        grams = []
        for d in docs:
            for L in lengths:
                for s in range(len(d) - L + 1):
                    g = tuple(d[s:s + L])
                    if g not in grams:
                        grams.append(g)
        idx = {g: j for j, g in enumerate(grams)}
        C = np.zeros((len(docs), len(grams)))
        for i, d in enumerate(docs):
            for L in lengths:
                for s in range(len(d) - L + 1):
                    C[i, idx[tuple(d[s:s + L])]] += 1
        return grams, C

    def make_ngram_bag(docs, lengths, grams=None, C=None):
        if grams is None:
            grams, C = ngrams_of(docs, lengths)
        maxn = max(lengths) if lengths else 0
        rows = [list(g) + [""] * (maxn - len(g))
                for g in grams]
        return struct_of({
            "Counts": C,
            "Vocabulary": str_row(vocab_of(docs)),
            "Ngrams": StringArray(rows) if rows
            else StringArray([[]]),
            "NgramLengths": np.array([lengths], float),
            "NumNgrams": np.array([[float(len(grams))]]),
            "NumDocuments": np.array([[float(len(docs))]]),
        })

    def rebuild_bag_like(name, v, keep_cols=None,
                         keep_rows=None, vocab=None):
        """Filter a bag/ngram-bag by columns and/or rows."""
        d = dict(v.data[0][0])
        C = np.asarray(d["Counts"], float)
        if keep_rows is not None:
            C = C[keep_rows, :]
            d["NumDocuments"] = np.array(
                [[float(len(keep_rows))]])
        if is_bag(v):
            old = list(d["Vocabulary"].data[0]) \
                if d["Vocabulary"].data else []
            if vocab is not None:
                # extend vocabulary with zero columns
                extra = [w for w in vocab if w not in old]
                if extra:
                    C = np.hstack(
                        [C, np.zeros((C.shape[0],
                                      len(extra)))])
                    old = old + extra
                d["Vocabulary"] = str_row(old)
                d["NumWords"] = np.array(
                    [[float(len(old))]])
            elif keep_cols is not None:
                C = C[:, keep_cols]
                newv = [old[j] for j in range(len(old))
                        if keep_cols[j]]
                d["Vocabulary"] = str_row(newv)
                d["NumWords"] = np.array(
                    [[float(len(newv))]])
        else:
            if keep_cols is not None:
                C = C[:, keep_cols]
                rows = [r for j, r in
                        enumerate(d["Ngrams"].data)
                        if keep_cols[j]]
                d["Ngrams"] = StringArray(rows) if rows \
                    else StringArray([[]])
                d["NumNgrams"] = np.array(
                    [[float(len(rows))]])
        d["Counts"] = C
        return struct_of(d)

    # ---------- Porter stemmer (Porter 1980) ----------

    def porter(w):
        if len(w) <= 2:
            return w

        def cons(s, i):
            c = s[i]
            if c in "aeiou":
                return False
            if c == "y":
                return not cons(s, i - 1) if i > 0 else True
            return True

        def m(s):
            n, i = 0, 0
            while i < len(s) and cons(s, i):
                i += 1
            while i < len(s):
                while i < len(s) and not cons(s, i):
                    i += 1
                if i >= len(s):
                    break
                n += 1
                while i < len(s) and cons(s, i):
                    i += 1
            return n

        def vowel_in(s):
            return any(not cons(s, i) for i in range(len(s)))

        def doublec(s):
            return len(s) >= 2 and s[-1] == s[-2] \
                and cons(s, len(s) - 1)

        def cvc(s):
            return len(s) >= 3 and cons(s, len(s) - 3) \
                and not cons(s, len(s) - 2) \
                and cons(s, len(s) - 1) \
                and s[-1] not in "wxy"

        # step 1a
        if w.endswith("sses"):
            w = w[:-2]
        elif w.endswith("ies"):
            w = w[:-2]
        elif w.endswith("ss"):
            pass
        elif w.endswith("s"):
            w = w[:-1]
        # step 1b
        flag = False
        if w.endswith("eed"):
            if m(w[:-3]) > 0:
                w = w[:-1]
        else:
            if w.endswith("ed") and vowel_in(w[:-2]):
                w, flag = w[:-2], True
            elif w.endswith("ing") and vowel_in(w[:-3]):
                w, flag = w[:-3], True
            if flag:
                if w.endswith(("at", "bl", "iz")):
                    w += "e"
                elif doublec(w) and w[-1] not in "lsz":
                    w = w[:-1]
                elif m(w) == 1 and cvc(w):
                    w += "e"
        # step 1c
        if w.endswith("y") and vowel_in(w[:-1]):
            w = w[:-1] + "i"
        # step 2
        step2 = [("ational", "ate"), ("tional", "tion"),
                 ("enci", "ence"), ("anci", "ance"),
                 ("izer", "ize"), ("bli", "ble"),
                 ("alli", "al"), ("entli", "ent"),
                 ("eli", "e"), ("ousli", "ous"),
                 ("ization", "ize"), ("ation", "ate"),
                 ("ator", "ate"), ("alism", "al"),
                 ("iveness", "ive"), ("fulness", "ful"),
                 ("ousness", "ous"), ("aliti", "al"),
                 ("iviti", "ive"), ("biliti", "ble"),
                 ("logi", "log")]
        for suf, rep in step2:
            if w.endswith(suf):
                if m(w[:-len(suf)]) > 0:
                    w = w[:-len(suf)] + rep
                break
        # step 3
        step3 = [("icate", "ic"), ("ative", ""),
                 ("alize", "al"), ("iciti", "ic"),
                 ("ical", "ic"), ("ful", ""), ("ness", "")]
        for suf, rep in step3:
            if w.endswith(suf):
                if m(w[:-len(suf)]) > 0:
                    w = w[:-len(suf)] + rep
                break
        # step 4
        step4 = ["al", "ance", "ence", "er", "ic", "able",
                 "ible", "ant", "ement", "ment", "ent",
                 "ion", "ism", "ate", "iti", "ous", "ive", "ou",
                 "ize"]
        for suf in sorted(step4, key=len, reverse=True):
            if w.endswith(suf):
                stem = w[:-len(suf)]
                if suf == "ion" and not (
                        stem and stem[-1] in "st"):
                    break
                if m(stem) > 1:
                    w = stem
                break
        # step 5a
        if w.endswith("e"):
            stem = w[:-1]
            if m(stem) > 1 or (m(stem) == 1
                               and not cvc(stem)):
                w = stem
        # step 5b
        if m(w) > 1 and doublec(w) and w.endswith("l"):
            w = w[:-1]
        return w

    # ---------- constructors ----------

    def b_tokenized_document(it, a):
        if len(a) == 0:
            return make_docs([[]])
        opts = name_value(
            "tokenizedDocument", list(a[1:]),
            ["TokenizeMethod", "DetectPatterns",
             "CustomTokens", "RegularExpressions",
             "TopLevelDomains", "Language"])
        method = "unicode"
        if "TokenizeMethod" in opts:
            method = text_opt(
                "tokenizedDocument", opts["TokenizeMethod"],
                "TokenizeMethod",
                ["unicode", "mecab", "none"]).lower()
            if method == "mecab":
                err("tokenizedDocument",
                    "TokenizeMethod mecab ساخته نشده است؛ "
                    "unicode یا none به کار ببر")
        if "Language" in opts:
            lang = text_opt("tokenizedDocument",
                            opts["Language"], "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("tokenizedDocument",
                    f"Language {lang} ساخته نشده است؛ "
                    "فقط en هست")
        patterns = "all"
        if "DetectPatterns" in opts:
            pv = opts["DetectPatterns"]
            t = text_of(pv)
            if t is not None and t.strip().lower() in (
                    "all", "none"):
                patterns = t.strip().lower()
                if patterns == "none":
                    patterns = set()
            else:
                names = [x.strip().lower() for x in
                         texts_of("tokenizedDocument", pv,
                                  "DetectPatterns")]
                allowed = {p[0] for p in COMPLEX}
                bad = [x for x in names if x not in allowed]
                if bad:
                    err("tokenizedDocument",
                        f"DetectPatterns {bad[0]!r} شناخته "
                        "نیست")
                patterns = set(names)
        custom = []
        if "CustomTokens" in opts:
            if isinstance(opts["CustomTokens"], StructArray):
                err("tokenizedDocument",
                    "CustomTokens جدولی ساخته نشده است")
            custom = texts_of("tokenizedDocument",
                              opts["CustomTokens"],
                              "CustomTokens")
        regexps = []
        if "RegularExpressions" in opts:
            if isinstance(opts["RegularExpressions"],
                          StructArray):
                err("tokenizedDocument",
                    "RegularExpressions جدولی ساخته نشده است")
            for pat in texts_of("tokenizedDocument",
                                opts["RegularExpressions"],
                                "RegularExpressions"):
                try:
                    regexps.append(re.compile(pat))
                except re.error:
                    err("tokenizedDocument",
                        f"RegularExpressions {pat!r} معتبر "
                        "نیست")
        if "TopLevelDomains" in opts:
            texts_of("tokenizedDocument",
                     opts["TopLevelDomains"],
                     "TopLevelDomains")  # accepted, pinned
        v = a[0]
        if method == "none":
            if isinstance(v, CellArray) and v.data and \
                    isinstance(v.data[0][0], StringArray):
                docs = []
                for row in v.data:
                    for sa in row:
                        docs.append(
                            [x for r in sa.data for x in r])
                return make_docs(docs)
            if isinstance(v, StringArray):
                if v.shape[0] <= 1:
                    return make_docs(
                        [[x for r in v.data for x in r]])
                err("tokenizedDocument",
                    "با TokenizeMethod none سند یگانه بردار "
                    "سطری واژه‌هاست")
            if isinstance(v, CellArray):
                return make_docs([texts_of(
                    "tokenizedDocument", v)])
            err("tokenizedDocument",
                "با TokenizeMethod none ورودی واژه‌هاست")
        if isinstance(v, StringArray):
            texts = [x for row in v.data for x in row] \
                if v.shape[1] == 1 or v.size <= 1 else \
                [v.data[i][j]
                 for j in range(v.shape[1])
                 for i in range(v.shape[0])]
            return make_docs(
                [tokenize(t, patterns, custom, regexps)
                 for t in texts])
        if isinstance(v, CellArray):
            return make_docs(
                [tokenize(t, patterns, custom, regexps)
                 for t in texts_of("tokenizedDocument", v)])
        t = text_of(v)
        if t is not None:
            return make_docs(
                [tokenize(t, patterns, custom, regexps)])
        err("tokenizedDocument",
            "ورودی رشته یا آرایهٔ رشته یا سلول است")

    def counts_arg(name, v):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, "counts ماتریس عددی است")
        C = np.asarray(as_array(v), float)
        if C.ndim != 2 or np.any(C < 0) or \
                np.any(C != np.round(C)):
            err(name, "counts ماتریس نامنفی صحیح است")
        return C

    def b_bag_of_words(it, a):
        if len(a) == 0:
            return make_bag([], [])
        if len(a) == 2 and not is_docs(a[0]):
            vocab = texts_of("bagOfWords", a[0],
                             "vocabulary")
            C = counts_arg("bagOfWords", a[1])
            if C.shape[1] != len(vocab):
                err("bagOfWords",
                    "ستون‌های counts با vocabulary نمی‌خواند")
            return struct_of({
                "NumWords": np.array([[float(len(vocab))]]),
                "Counts": C,
                "Vocabulary": str_row(vocab),
                "NumDocuments": np.array(
                    [[float(C.shape[0])]]),
            })
        need_args("bagOfWords", a, 1, 1)
        docs = parse_docs_input("bagOfWords", a[0])
        return make_bag(docs)

    def parse_lengths(name, v):
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)):
            err(name, "NgramLengths بردار صحیح مثبت است")
        arr = np.asarray(as_array(v), float).ravel()
        if arr.size == 0 or np.any(arr < 1) or \
                np.any(arr != np.round(arr)):
            err(name, "NgramLengths بردار صحیح مثبت است")
        return [int(x) for x in arr]

    def b_bag_of_ngrams(it, a):
        if len(a) == 0:
            return make_ngram_bag([], [2], [], np.zeros((0, 0)))
        # (uniqueNgrams, counts) form
        if len(a) >= 2 and isinstance(a[0], StringArray) \
                and text_of(a[1]) is None and not isinstance(
                    a[1], (CellArray, StructArray,
                           StringArray)):
            grams = [tuple(x for x in row if x != "")
                     for row in a[0].data]
            C = counts_arg("bagOfNgrams", a[1])
            if C.shape[1] != len(grams):
                err("bagOfNgrams",
                    "ستون‌های counts با uniqueNgrams "
                    "نمی‌خواند")
            lengths = sorted({len(g) for g in grams}) or [2]
            docs_vocab = []
            for g in grams:
                for w in g:
                    if w not in docs_vocab:
                        docs_vocab.append(w)
            bag = make_ngram_bag(
                [[]] * C.shape[0], lengths, grams, C)
            d = dict(bag.data[0][0])
            d["Vocabulary"] = str_row(docs_vocab)
            return struct_of(d)
        opts = name_value("bagOfNgrams", list(a[1:]),
                          ["NgramLengths"])
        lengths = [2]
        if "NgramLengths" in opts:
            lengths = parse_lengths(
                "bagOfNgrams", opts["NgramLengths"])
        docs = parse_docs_input("bagOfNgrams", a[0])
        return make_ngram_bag(docs, lengths)

    # ---------- bag / document editing ----------

    def b_add_document(it, a):
        need_args("addDocument", a, 2, 2)
        docs = parse_docs_input("addDocument", a[1])
        if is_bag(a[0]):
            vocab, C, _ = bag_parts("addDocument", a[0])
            newv = list(vocab)
            for d in docs:
                for w in d:
                    if w not in newv:
                        newv.append(w)
            bag = rebuild_bag_like("addDocument", a[0],
                                   vocab=newv)
            d = dict(bag.data[0][0])
            d["Counts"] = np.vstack(
                [d["Counts"], counts_of(docs, newv)])
            d["NumDocuments"] = np.array(
                [[float(d["Counts"].shape[0])]])
            return struct_of(d)
        if is_ngram_bag(a[0]):
            d0 = a[0].data[0][0]
            lengths = [int(x) for x in
                       np.asarray(d0["NgramLengths"],
                                  float).ravel()]
            grams, C, _ = bag_parts("addDocument", a[0])
            newg, newC = ngrams_of(docs, lengths)
            allg = list(grams)
            for g in newg:
                if g not in allg:
                    allg.append(g)
            idx = {g: j for j, g in enumerate(allg)}
            top = np.zeros((C.shape[0], len(allg)))
            for j, g in enumerate(grams):
                top[:, idx[g]] = C[:, j]
            bot = np.zeros((len(docs), len(allg)))
            for j, g in enumerate(newg):
                bot[:, idx[g]] = newC[:, j]
            vocab = list(d0["Vocabulary"].data[0]) \
                if d0["Vocabulary"].data else []
            for doc in docs:
                for w in doc:
                    if w not in vocab:
                        vocab.append(w)
            bag = make_ngram_bag(
                [[]] * (C.shape[0] + len(docs)), lengths,
                allg, np.vstack([top, bot]))
            d = dict(bag.data[0][0])
            d["Vocabulary"] = str_row(vocab)
            return struct_of(d)
        err("addDocument", "ورودی نخست مدل bag است")

    def parse_index(name, v, n):
        if isinstance(v, (CellArray, StructArray,
                          StringArray)) or \
                text_of(v) is not None:
            err(name, "نمایه بردار عددی یا منطقی است")
        arr = np.asarray(as_array(v))
        if arr.dtype == bool:
            flat = arr.ravel(order="F")
            if flat.size != n:
                err(name, "نمایهٔ منطقی هم‌اندازهٔ سندها است")
            return [i for i in range(n) if flat[i]]
        arr = np.asarray(arr, float).ravel()
        if np.any(arr != np.round(arr)) or \
                np.any(arr < 1) or np.any(arr > n):
            err(name, "نمایه میان 1 و شمار سندها است")
        return [int(x) - 1 for x in arr]

    def b_remove_document(it, a):
        need_args("removeDocument", a, 2, 2)
        if not (is_bag(a[0]) or is_ngram_bag(a[0])):
            err("removeDocument", "ورودی نخست مدل bag است")
        _, C, n = bag_parts("removeDocument", a[0])
        drop = set(parse_index("removeDocument", a[1], n))
        keep = [i for i in range(n) if i not in drop]
        return rebuild_bag_like("removeDocument", a[0],
                                keep_rows=keep)

    def count_threshold(name, v):
        x = scalar(name, v, "count")
        if x != int(x) or x < 0:
            err(name, "count صحیح نامنفی است")
        return int(x)

    def b_remove_infrequent_words(it, a):
        need_args("removeInfrequentWords", a, 2, 2)
        if not is_bag(a[0]):
            err("removeInfrequentWords",
                "ورودی نخست bagOfWords است")
        cnt = count_threshold("removeInfrequentWords", a[1])
        _, C, _ = bag_parts("removeInfrequentWords", a[0])
        keep = C.sum(axis=0) > cnt
        return rebuild_bag_like("removeInfrequentWords",
                                a[0], keep_cols=keep)

    def b_remove_infrequent_ngrams(it, a):
        need_args("removeInfrequentNgrams", a, 2)
        if not is_ngram_bag(a[0]):
            err("removeInfrequentNgrams",
                "ورودی نخست bagOfNgrams است")
        cnt = count_threshold("removeInfrequentNgrams",
                              a[1])
        opts = name_value("removeInfrequentNgrams",
                          list(a[2:]), ["NgramLengths"])
        grams, C, _ = bag_parts("removeInfrequentNgrams",
                                a[0])
        lengths = None
        if "NgramLengths" in opts:
            lengths = set(parse_lengths(
                "removeInfrequentNgrams",
                opts["NgramLengths"]))
        tot = C.sum(axis=0)
        keep = np.array([
            tot[j] > cnt or (lengths is not None
                             and len(grams[j]) not in lengths)
            for j in range(len(grams))])
        return rebuild_bag_like("removeInfrequentNgrams",
                                a[0], keep_cols=keep)

    def ngram_rows(name, v):
        if isinstance(v, StringArray):
            if v.shape[0] == 1:
                return [tuple(x for x in v.data[0]
                              if x != "")]
            return [tuple(x for x in row if x != "")
                    for row in v.data]
        if isinstance(v, CellArray):
            return [tuple(texts_of(name, v))]
        t = text_of(v)
        if t is not None:
            return [(t,)]
        err(name, "n-gram آرایهٔ رشته‌ای است")

    def b_remove_ngrams(it, a):
        need_args("removeNgrams", a, 2, 2)
        if not is_ngram_bag(a[0]):
            err("removeNgrams", "ورودی نخست bagOfNgrams است")
        drop = set(ngram_rows("removeNgrams", a[1]))
        grams, _, _ = bag_parts("removeNgrams", a[0])
        keep = np.array([g not in drop for g in grams])
        return rebuild_bag_like("removeNgrams", a[0],
                                keep_cols=keep)

    def b_remove_empty_documents(it, a):
        need_args("removeEmptyDocuments", a, 1, 1)
        v = a[0]
        if is_docs(v):
            docs = docs_of("removeEmptyDocuments", v)
            keep = [i for i, d in enumerate(docs) if d]
            removed = [i + 1 for i, d in enumerate(docs)
                       if not d]
            out = make_docs([docs[i] for i in keep])
        elif is_bag(v) or is_ngram_bag(v):
            _, C, n = bag_parts("removeEmptyDocuments", v)
            keep = [i for i in range(n)
                    if C[i].sum() > 0]
            removed = [i + 1 for i in range(n)
                       if C[i].sum() == 0]
            out = rebuild_bag_like("removeEmptyDocuments",
                                   v, keep_rows=keep)
        else:
            err("removeEmptyDocuments",
                "ورودی سند یا مدل bag است")
        return multi_out(it, [out, np.array(
            [[float(x)] for x in removed]).reshape(-1, 1)
            if removed else np.zeros((0, 1))])

    def filter_words(name, v, drop_pred):
        if is_docs(v):
            docs = docs_of(name, v)
            return make_docs(
                [[w for w in d if not drop_pred(w)]
                 for d in docs])
        if is_bag(v):
            vocab, _, _ = bag_parts(name, v)
            keep = np.array([not drop_pred(w)
                             for w in vocab])
            return rebuild_bag_like(name, v,
                                    keep_cols=keep)
        err(name, "ورودی سند یا bagOfWords است")

    def b_remove_words(it, a):
        need_args("removeWords", a, 2, 2)
        words = set(texts_of("removeWords", a[1], "words"))
        return filter_words("removeWords", a[0],
                            lambda w: w in words)

    def length_arg(name, a):
        need_args(name, a, 2, 2)
        x = scalar(name, a[1], "length")
        if x != int(x) or x < 0:
            err(name, "length صحیح نامنفی است")
        return int(x)

    def b_remove_short_words(it, a):
        n = length_arg("removeShortWords", a)
        if n == 0:
            err("removeShortWords",
                "length صحیح مثبت است")
        return filter_words("removeShortWords", a[0],
                            lambda w: len(w) <= n)

    def b_remove_long_words(it, a):
        n = length_arg("removeLongWords", a)
        if n == 0:
            err("removeLongWords", "length صحیح مثبت است")
        return filter_words("removeLongWords", a[0],
                            lambda w: len(w) >= n)

    def b_remove_stop_words(it, a):
        need_args("removeStopWords", a, 1)
        opts = name_value("removeStopWords", list(a[1:]),
                          ["IgnoreCase", "Language"])
        if "Language" in opts:
            lang = text_opt("removeStopWords",
                            opts["Language"], "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("removeStopWords",
                    f"Language {lang} ساخته نشده است")
        ignore = True
        if "IgnoreCase" in opts:
            ignore = bool_opt("removeStopWords",
                              opts["IgnoreCase"],
                              "IgnoreCase")
        stops = set(STOP_WORDS)
        if ignore:
            return filter_words(
                "removeStopWords", a[0],
                lambda w: w.lower() in stops)
        return filter_words("removeStopWords", a[0],
                            lambda w: w in stops)

    def b_stop_words(it, a):
        need_args("stopWords", a, 0, 1)
        if a:
            lang = text_opt("stopWords", a[0], "language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("stopWords",
                    f"زبان {lang} ساخته نشده است؛ فقط en هست")
        return str_row(STOP_WORDS)

    def b_normalize_words(it, a):
        need_args("normalizeWords", a, 1)
        opts = name_value("normalizeWords", list(a[1:]),
                          ["Style", "Language"])
        if "Style" in opts:
            style = text_opt("normalizeWords",
                             opts["Style"], "Style",
                             ["stem", "lemma"]).lower()
            if style == "lemma":
                err("normalizeWords",
                    "Style lemma ساخته نشده است؛ stem هست")
        if "Language" in opts:
            lang = text_opt("normalizeWords",
                            opts["Language"], "Language",
                            ["en", "ja", "de", "ko"]).lower()
            if lang != "en":
                err("normalizeWords",
                    f"Language {lang} ساخته نشده است")

        def stem(w):
            return porter(w.lower()) if w.isalpha() else w

        v = a[0]
        if is_docs(v):
            docs = docs_of("normalizeWords", v)
            return make_docs([[stem(w) for w in d]
                              for d in docs])
        if isinstance(v, StringArray):
            return StringArray(
                [[stem(x) for x in row] for row in v.data])
        if isinstance(v, CellArray):
            words = texts_of("normalizeWords", v)
            return CellArray([[stem(w) for w in words]])
        t = text_of(v)
        if t is not None:
            return stem(t)
        err("normalizeWords",
            "ورودی سند یا واژه‌هاست")

    def b_replace_words(it, a):
        need_args("replaceWords", a, 3, 3)
        if not is_docs(a[0]):
            err("replaceWords", "ورودی نخست سند است")
        old = texts_of("replaceWords", a[1], "oldWords")
        new = texts_of("replaceWords", a[2], "newWords")
        if len(new) == 1 and len(old) > 1:
            new = new * len(old)
        if len(old) != len(new):
            err("replaceWords",
                "oldWords و newWords هم‌شمارند")
        mp = dict(zip(old, new))
        docs = docs_of("replaceWords", a[0])
        return make_docs([[mp.get(w, w) for w in d]
                          for d in docs])

    # ---------- text cleaning ----------

    def map_text(name, v, fn):
        if is_docs(v):
            docs = docs_of(name, v)
            return make_docs(
                [[w for w in d if fn(w) != ""]
                 for d in docs])
        if isinstance(v, StringArray):
            return StringArray(
                [[fn(x) for x in row] for row in v.data])
        if isinstance(v, CellArray):
            return CellArray(
                [[fn(t) for t in texts_of(name, v)]])
        t = text_of(v)
        if t is not None:
            return fn(t)
        err(name, "ورودی متن یا سند است")

    def b_erase_punctuation(it, a):
        need_args("erasePunctuation", a, 1, 1)
        if is_docs(a[0]):
            docs = docs_of("erasePunctuation", a[0])
            return make_docs(
                [[w for w in d
                  if any(c.isalnum() for c in w)]
                 for d in docs])
        return map_text(
            "erasePunctuation", a[0],
            lambda t: "".join(
                c for c in t
                if c not in _string.punctuation))

    def b_erase_tags(it, a):
        need_args("eraseTags", a, 1, 1)
        return map_text(
            "eraseTags", a[0],
            lambda t: re.sub(r"<[^>]*>", "", t))

    def b_erase_urls(it, a):
        need_args("eraseURLs", a, 1, 1)
        return map_text(
            "eraseURLs", a[0],
            lambda t: re.sub(r"https?://[^\s]+", "", t))

    def b_decode_html_entities(it, a):
        need_args("decodeHTMLEntities", a, 1, 1)
        return map_text("decodeHTMLEntities", a[0],
                        _html.unescape)

    def b_split_sentences(it, a):
        need_args("splitSentences", a, 1, 1)
        t = text_of(a[0])
        if t is None and isinstance(a[0], StringArray) \
                and a[0].size == 1:
            t = a[0].data[0][0]
        if t is None:
            err("splitSentences", "ورودی متن اسکالر است")
        parts = re.findall(r"[^.!?]+[.!?]*", t)
        sents = [p.strip() for p in parts if p.strip()]
        return str_col(sents)

    # ---------- document accessors ----------

    def b_join_words(it, a):
        need_args("joinWords", a, 1, 2)
        if not is_docs(a[0]):
            err("joinWords", "ورودی سند است")
        delim = " "
        if len(a) == 2:
            delim = text_opt("joinWords", a[1], "delimiter")
        docs = docs_of("joinWords", a[0])
        return str_col([delim.join(d) for d in docs])

    def b_doc2cell(it, a):
        need_args("doc2cell", a, 1, 1)
        if not is_docs(a[0]):
            err("doc2cell", "ورودی سند است")
        docs = docs_of("doc2cell", a[0])
        return CellArray([[str_row(d)] for d in docs])

    def b_doclength(it, a):
        need_args("doclength", a, 1, 1)
        if not is_docs(a[0]):
            err("doclength", "ورودی سند است")
        docs = docs_of("doclength", a[0])
        return np.array([[float(len(d))] for d in docs])

    def b_contains_words(it, a):
        need_args("containsWords", a, 2, 2)
        if not is_docs(a[0]):
            err("containsWords", "ورودی نخست سند است")
        words = texts_of("containsWords", a[1], "words")
        docs = docs_of("containsWords", a[0])
        return np.array([[w in d for w in words]
                         for d in docs], dtype=bool)

    def b_contains_ngrams(it, a):
        need_args("containsNgrams", a, 2, 2)
        if not is_docs(a[0]):
            err("containsNgrams", "ورودی نخست سند است")
        grams = ngram_rows("containsNgrams", a[1])
        docs = docs_of("containsNgrams", a[0])
        out = []
        for d in docs:
            row = []
            for g in grams:
                L = len(g)
                row.append(any(
                    tuple(d[s:s + L]) == g
                    for s in range(len(d) - L + 1)))
            out.append(row)
        return np.array(out, dtype=bool)

    def b_token_details(it, a):
        need_args("tokenDetails", a, 1, 1)
        if not is_docs(a[0]):
            err("tokenDetails", "ورودی سند است")
        docs = docs_of("tokenDetails", a[0])
        toks, nums, types, langs = [], [], [], []
        for i, d in enumerate(docs):
            for w in d:
                toks.append(w)
                nums.append(float(i + 1))
                types.append(token_type(w))
                langs.append("en")
        return TableArray(
            ["Token", "DocumentNumber", "Type", "Language"],
            [str_col(toks),
             np.array([[x] for x in nums]).reshape(-1, 1)
             if nums else np.zeros((0, 1)),
             str_col(types), str_col(langs)])

    # ---------- top-k ----------

    def topk_args(name, a):
        k = 5
        rest = list(a[1:])
        if rest and text_of(rest[0]) is None and \
                not isinstance(rest[0], (CellArray,
                                         StructArray,
                                         StringArray)):
            x = scalar(name, rest[0], "k")
            if x != int(x) or x < 1:
                err(name, "k صحیح مثبت است")
            k = int(x)
            rest = rest[1:]
        opts = name_value(name, rest, ["CaseSensitive"])
        case = True
        if "CaseSensitive" in opts:
            case = bool_opt(name, opts["CaseSensitive"],
                            "CaseSensitive")
        return k, case

    def b_topkwords(it, a):
        need_args("topkwords", a, 1)
        if not is_bag(a[0]):
            err("topkwords", "ورودی نخست bagOfWords است")
        k, case = topk_args("topkwords", a)
        vocab, C, _ = bag_parts("topkwords", a[0])
        tot = C.sum(axis=0)
        if case:
            labels, vals = list(vocab), tot
        else:
            merged = {}
            order = []
            for w, t in zip(vocab, tot):
                key = w.lower()
                if key not in merged:
                    merged[key] = 0.0
                    order.append(key)
                merged[key] += t
            labels = order
            vals = np.array([merged[x] for x in order])
        idx = sorted(range(len(labels)),
                     key=lambda j: (-vals[j], j))[:k]
        return TableArray(
            ["Word", "Count"],
            [str_col([labels[j] for j in idx]),
             vals[idx].reshape(-1, 1) if idx
             else np.zeros((0, 1))])

    def b_topkngrams(it, a):
        need_args("topkngrams", a, 1)
        if not is_ngram_bag(a[0]):
            err("topkngrams", "ورودی نخست bagOfNgrams است")
        k, case = topk_args("topkngrams", a)
        grams, C, _ = bag_parts("topkngrams", a[0])
        tot = C.sum(axis=0)
        if case:
            labels = [" ".join(g) for g in grams]
            lens = [len(g) for g in grams]
            vals = tot
        else:
            merged, order, lens_map = {}, [], {}
            for g, t in zip(grams, tot):
                key = " ".join(g).lower()
                if key not in merged:
                    merged[key] = 0.0
                    order.append(key)
                    lens_map[key] = len(g)
                merged[key] += t
            labels = order
            lens = [lens_map[x] for x in order]
            vals = np.array([merged[x] for x in order])
        idx = sorted(range(len(labels)),
                     key=lambda j: (-vals[j], j))[:k]
        return TableArray(
            ["Ngram", "Count", "NgramLength"],
            [str_col([labels[j] for j in idx]),
             vals[idx].reshape(-1, 1) if idx
             else np.zeros((0, 1)),
             np.array([[float(lens[j])] for j in idx])
             .reshape(-1, 1) if idx else np.zeros((0, 1))])

    # ---------- similarity ----------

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

    def sim_inputs(name, a, opt_names):
        """Return (counts, query_counts_or_None, opts)."""
        if not a:
            err(name, "ورودی سند یا مدل bag است")
        rest = list(a[1:])
        queries = None
        if rest and not (text_of(rest[0]) is not None
                         and text_of(rest[0]).strip().lower()
                         in [o.lower() for o in opt_names]):
            queries = rest[0]
            rest = rest[1:]
        opts = name_value(name, rest, opt_names)
        if is_bag(a[0]) or is_ngram_bag(a[0]):
            vocab, C, _ = bag_parts(name, a[0])
            if queries is None:
                return C, None, opts
            if is_bag(queries) or is_ngram_bag(queries):
                qvocab, QC, _ = bag_parts(name, queries)
                Q = np.zeros((QC.shape[0], len(vocab)))
                pos = {w: j for j, w in enumerate(vocab)}
                for j, w in enumerate(qvocab):
                    if w in pos:
                        Q[:, pos[w]] = QC[:, j]
                return C, Q, opts
            qdocs = parse_docs_input(name, queries)
            if is_ngram_bag(a[0]):
                lengths = sorted({len(g) for g in vocab})
                qgrams, QC = ngrams_of(qdocs, lengths)
                Q = np.zeros((QC.shape[0], len(vocab)))
                pos = {g: j for j, g in enumerate(vocab)}
                for j, g in enumerate(qgrams):
                    if g in pos:
                        Q[:, pos[g]] = QC[:, j]
                return C, Q, opts
            return C, counts_of(qdocs, vocab), opts
        docs = parse_docs_input(name, a[0])
        vocab = vocab_of(docs)
        C = counts_of(docs, vocab)
        if queries is None:
            return C, None, opts
        if is_bag(queries) or is_ngram_bag(queries):
            qvocab, QC, _ = bag_parts(name, queries)
            Q = np.zeros((QC.shape[0], len(vocab)))
            pos = {w: j for j, w in enumerate(vocab)}
            for j, w in enumerate(qvocab):
                if w in pos:
                    Q[:, pos[w]] = QC[:, j]
            return C, Q, opts
        qdocs = parse_docs_input(name, queries)
        return C, counts_of(qdocs, vocab), opts

    def b_cosine_similarity(it, a):
        need_args("cosineSimilarity", a, 1)
        # numeric matrix form
        if text_of(a[0]) is None and not isinstance(
                a[0], (CellArray, StructArray, StringArray)):
            M1 = np.asarray(as_array(a[0]), float)
            if M1.ndim != 2:
                err("cosineSimilarity",
                    "ماتریس عددی دوبعدی است")
            if len(a) > 1:
                M2 = np.asarray(as_array(a[1]), float)
                if M2.ndim != 2 or \
                        M2.shape[1] != M1.shape[1]:
                    err("cosineSimilarity",
                        "دو ماتریس هم‌ستون‌اند")
            else:
                M2 = M1
            na = np.linalg.norm(M1, axis=1)
            nb = np.linalg.norm(M2, axis=1)
            den = np.outer(na, nb)
            return np.where(
                den > 0,
                M1 @ M2.T / np.where(den > 0, den, 1), 0.0)
        C, Q, opts = sim_inputs(
            "cosineSimilarity", a,
            ["TFWeight", "IDFWeight", "IDFCorrection"])
        tfw, idfw, corr = "raw", "normal", 0.25
        if "TFWeight" in opts:
            tfw = text_opt("cosineSimilarity",
                           opts["TFWeight"], "TFWeight",
                           ["raw", "binary", "log"]).lower()
        if "IDFWeight" in opts:
            idfw = text_opt("cosineSimilarity",
                            opts["IDFWeight"], "IDFWeight",
                            IDF_WEIGHTS).lower()
        if "IDFCorrection" in opts:
            corr = scalar("cosineSimilarity",
                          opts["IDFCorrection"],
                          "IDFCorrection")
            if corr < 0:
                err("cosineSimilarity",
                    "IDFCorrection نامنفی است")
        w = idf_of(C, idfw, corr)
        A = tf_of(C, tfw) * w
        B = A if Q is None else tf_of(Q, tfw) * w
        na = np.linalg.norm(A, axis=1)
        nb = np.linalg.norm(B, axis=1)
        den = np.outer(na, nb)
        return np.where(den > 0,
                        A @ B.T / np.where(den > 0, den, 1),
                        0.0)

    def b_bm25_similarity(it, a):
        need_args("bm25Similarity", a, 1)
        C, Q, opts = sim_inputs(
            "bm25Similarity", a,
            ["IDFWeight", "TFScaling",
             "DocumentLengthScaling", "IDFCorrection",
             "DocumentLengthCorrection"])
        idfw, k, b, corr, delta = \
            "textrank", 1.2, 0.75, 0.25, 0.0
        if "IDFWeight" in opts:
            idfw = text_opt("bm25Similarity",
                            opts["IDFWeight"], "IDFWeight",
                            IDF_WEIGHTS).lower()
        if "TFScaling" in opts:
            k = scalar("bm25Similarity", opts["TFScaling"],
                       "TFScaling")
            if k < 0:
                err("bm25Similarity", "TFScaling نامنفی است")
        if "DocumentLengthScaling" in opts:
            b = scalar("bm25Similarity",
                       opts["DocumentLengthScaling"],
                       "DocumentLengthScaling")
            if not 0 <= b <= 1:
                err("bm25Similarity",
                    "DocumentLengthScaling میان 0 و 1 است")
        if "IDFCorrection" in opts:
            corr = scalar("bm25Similarity",
                          opts["IDFCorrection"],
                          "IDFCorrection")
            if corr < 0:
                err("bm25Similarity",
                    "IDFCorrection نامنفی است")
        if "DocumentLengthCorrection" in opts:
            delta = scalar(
                "bm25Similarity",
                opts["DocumentLengthCorrection"],
                "DocumentLengthCorrection")
            if delta < 0:
                err("bm25Similarity",
                    "DocumentLengthCorrection نامنفی است")
        if Q is None:
            Q = C
        N = C.shape[0]
        lens = C.sum(axis=1)
        avg = lens.mean() if N else 0.0
        w = idf_of(C, idfw, corr)
        out = np.zeros((N, Q.shape[0]))
        for i in range(N):
            K = k * (1 - b + b * (lens[i] / avg
                                  if avg else 0.0))
            f = C[i]
            sat = np.where(
                f > 0, f * (k + 1) / (f + K) + delta, 0.0)
            out[i] = Q @ (w * sat)
        return out

    def b_edit_distance(it, a):
        need_args("editDistance", a, 2, 2)

        def seq(v):
            if is_docs(v):
                docs = docs_of("editDistance", v)
                if len(docs) != 1:
                    err("editDistance",
                        "سند اسکالر است")
                return docs[0]
            t = text_of(v)
            if t is not None:
                return t
            err("editDistance",
                "ورودی رشته یا سند اسکالر است")

        x, y = seq(a[0]), seq(a[1])
        if type(x) is not type(y):
            err("editDistance",
                "دو ورودی هم‌نوع‌اند: هر دو رشته یا هر دو سند")
        prev = list(range(len(y) + 1))
        for i, ca in enumerate(x, 1):
            cur = [i]
            for j, cb in enumerate(y, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                               prev[j - 1] + (ca != cb)))
            prev = cur
        return np.array([[float(prev[-1])]])

    # ---------- registration ----------

    S = {}

    def add(nm, fn, help_text, arity):
        S[nm] = (fn, help_text, arity, cat)

    add("tokenizedDocument", b_tokenized_document,
        "documents = tokenizedDocument(str,Name,Value)\n"
        "سندهای توکن‌شده؛ ساختار با Vocabulary و "
        "NumDocuments و Documents. گزینه‌ها: TokenizeMethod "
        "('unicode' پیش‌فرض یا 'none') و DetectPatterns "
        "('all' پیش‌فرض یا 'none' یا فهرست هشتگ و منشن و "
        "نشانی و ایمیل و ایموجی متنی) و CustomTokens و "
        "RegularExpressions و Language (فقط 'en').\n"
        "مثال: d = tokenizedDocument(\"the cat sat\")",
        (-1, 1))
    add("bagOfWords", b_bag_of_words,
        "bag = bagOfWords(documents)\n"
        "مدل کیسهٔ واژه با NumWords و Counts و Vocabulary و "
        "NumDocuments؛ واژگان به ترتیب نخستین‌دید. صورت "
        "bagOfWords(vocabulary,counts) و bagOfWords() تهی "
        "نیز هست.\n"
        "مثال: b = bagOfWords(tokenizedDocument("
        "\"cat dog cat\"))", (-1, 1))
    add("bagOfNgrams", b_bag_of_ngrams,
        "bag = bagOfNgrams(documents,'NgramLengths',lengths)\n"
        "مدل کیسهٔ n-gram؛ lengths پیش‌فرض 2 است. میدان‌ها: "
        "Counts و Vocabulary و Ngrams و NgramLengths و "
        "NumNgrams و NumDocuments.\n"
        "مثال: b = bagOfNgrams(tokenizedDocument("
        "\"cat dog cat\"))", (-1, 1))
    add("addDocument", b_add_document,
        "bag = addDocument(bag,documents)\n"
        "افزودن سند به مدل کیسهٔ واژه یا n-gram؛ واژگان تازه "
        "به پایان افزوده می‌شوند.\n"
        "مثال: b = addDocument(bagOfWords("
        "tokenizedDocument(\"cat\")),tokenizedDocument("
        "\"dog\"))", (2, 1))
    add("removeDocument", b_remove_document,
        "bag = removeDocument(bag,idx)\n"
        "حذف سندهای نمایهٔ idx از مدل.\n"
        "مثال: b = removeDocument(bagOfWords("
        "tokenizedDocument([\"cat\";\"dog\"])),2)", (2, 1))
    add("removeInfrequentWords", b_remove_infrequent_words,
        "bag = removeInfrequentWords(bag,count)\n"
        "حذف واژه‌هایی که در مجموع حداکثر count بار آمده‌اند.\n"
        "مثال: b = removeInfrequentWords(bagOfWords("
        "tokenizedDocument(\"cat dog cat\")),1)", (2, 1))
    add("removeInfrequentNgrams",
        b_remove_infrequent_ngrams,
        "bag = removeInfrequentNgrams(bag,count)\n"
        "حذف n-gramهایی که در مجموع حداکثر count بار "
        "آمده‌اند؛ گزینهٔ NgramLengths فقط همان طول‌ها را "
        "می‌گیرد.\n"
        "مثال: b = removeInfrequentNgrams(bagOfNgrams("
        "tokenizedDocument(\"cat dog cat\")),1)", (-1, 1))
    add("removeNgrams", b_remove_ngrams,
        "bag = removeNgrams(bag,ngrams)\n"
        "حذف n-gramهای داده‌شده (هر سطر یک n-gram) از مدل.\n"
        "مثال: b = removeNgrams(bagOfNgrams("
        "tokenizedDocument(\"cat dog\")),[\"cat\" \"dog\"])",
        (2, 1))
    add("removeEmptyDocuments", b_remove_empty_documents,
        "[x,idx] = removeEmptyDocuments(x)\n"
        "حذف سندهای تهی از سند یا مدل؛ idx نمایهٔ حذف‌شده‌هاست.\n"
        "مثال: d = removeEmptyDocuments(tokenizedDocument("
        "[\"cat\";\"\"]))", (1, 2))
    add("removeWords", b_remove_words,
        "x = removeWords(x,words)\n"
        "حذف واژه‌های داده‌شده از سند یا مدل کیسهٔ واژه.\n"
        "مثال: d = removeWords(tokenizedDocument("
        "\"the cat\"),\"the\")", (2, 1))
    add("removeShortWords", b_remove_short_words,
        "x = removeShortWords(x,length)\n"
        "حذف واژه‌های با حداکثر length نویسه از سند یا مدل.\n"
        "مثال: d = removeShortWords(tokenizedDocument("
        "\"a cat sat\"),2)", (2, 1))
    add("removeLongWords", b_remove_long_words,
        "x = removeLongWords(x,length)\n"
        "حذف واژه‌های با دست‌کم length نویسه از سند یا مدل.\n"
        "مثال: d = removeLongWords(tokenizedDocument("
        "\"cat elephant\"),5)", (2, 1))
    add("removeStopWords", b_remove_stop_words,
        "documents = removeStopWords(documents)\n"
        "حذف واژه‌های توقف انگلیسی؛ گزینهٔ IgnoreCase "
        "پیش‌فرض true است.\n"
        "مثال: d = removeStopWords(tokenizedDocument("
        "\"the cat and the dog\"))", (-1, 1))
    add("stopWords", b_stop_words,
        "words = stopWords\n"
        "فهرست واژه‌های توقف انگلیسی خانه؛ همانی با فهرست "
        "MathWorks وارسی نشده است.\n"
        "مثال: w = stopWords()", (-1, 1))
    add("normalizeWords", b_normalize_words,
        "x = normalizeWords(x)\n"
        "ریشه‌یابی Porter واژه‌ها یا سند؛ Style فقط 'stem' "
        "است و 'lemma' ساخته نشده است.\n"
        "مثال: w = normalizeWords(\"running\")", (-1, 1))
    add("erasePunctuation", b_erase_punctuation,
        "x = erasePunctuation(x)\n"
        "حذف نشانه‌گذاری از متن یا توکن‌های نشانه‌گذاری از "
        "سند.\n"
        "مثال: s = erasePunctuation('Hello, world!')",
        (1, 1))
    add("eraseTags", b_erase_tags,
        "str = eraseTags(str)\n"
        "حذف برچسب‌های HTML و XML از متن.\n"
        "مثال: s = eraseTags('<p>Hello</p>')", (1, 1))
    add("eraseURLs", b_erase_urls,
        "str = eraseURLs(str)\n"
        "حذف نشانی‌های HTTP و HTTPS از متن.\n"
        "مثال: s = eraseURLs('see https://example.com now')",
        (1, 1))
    add("decodeHTMLEntities", b_decode_html_entities,
        "str = decodeHTMLEntities(str)\n"
        "بدل موجودیت‌های HTML و XML به نویسه.\n"
        "مثال: s = decodeHTMLEntities('Fish &amp; Chips')",
        (1, 1))
    add("topkwords", b_topkwords,
        "tbl = topkwords(bag,k)\n"
        "جدول پرتکرارترین واژه‌ها با Word و Count؛ k پیش‌فرض "
        "5 و گزینهٔ CaseSensitive پیش‌فرض true است.\n"
        "مثال: t = topkwords(bagOfWords(tokenizedDocument("
        "\"cat dog cat\")))", (-1, 1))
    add("topkngrams", b_topkngrams,
        "tbl = topkngrams(bag,k)\n"
        "جدول پرتکرارترین n-gramها با Ngram و Count و "
        "NgramLength؛ k پیش‌فرض 5 است.\n"
        "مثال: t = topkngrams(bagOfNgrams("
        "tokenizedDocument(\"cat dog cat dog\")))", (-1, 1))
    add("cosineSimilarity", b_cosine_similarity,
        "s = cosineSimilarity(documents) یا (bag,queries) "
        "یا (M1,M2)\n"
        "شباهت کسینوسی بر ماتریس tf-idf با TFWeight و "
        "IDFWeight مستند (پیش‌فرض raw و normal)؛ صورت "
        "ماتریسی سطرها را بردار می‌گیرد. خروجی ماتریس کامل "
        "است نه sparse.\n"
        "مثال: s = cosineSimilarity(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (-1, 1))
    add("bm25Similarity", b_bm25_similarity,
        "s = bm25Similarity(documents,queries,Name,Value)\n"
        "شباهت BM25 و BM25+ با گزینه‌های IDFWeight "
        "(پیش‌فرض textrank) و TFScaling (1.2) و "
        "DocumentLengthScaling (0.75) و IDFCorrection "
        "(0.25) و DocumentLengthCorrection (0). خروجی "
        "ماتریس کامل است نه sparse.\n"
        "مثال: s = bm25Similarity(tokenizedDocument("
        "[\"cat dog\";\"cat fish\"]))", (-1, 1))
    add("editDistance", b_edit_distance,
        "d = editDistance(str1,str2)\n"
        "فاصلهٔ ویرایش Levenshtein دو رشته یا دو سند اسکالر "
        "(توکنی).\n"
        "مثال: d = editDistance('kitten','sitting')",
        (2, 1))
    add("joinWords", b_join_words,
        "str = joinWords(documents,delimiter)\n"
        "چسباندن واژه‌های هر سند با delimiter (پیش‌فرض "
        "فاصله)؛ خروجی آرایهٔ رشتهٔ ستونی است.\n"
        "مثال: s = joinWords(tokenizedDocument("
        "\"cat dog\"))", (-1, 1))
    add("doc2cell", b_doc2cell,
        "c = doc2cell(documents)\n"
        "بدل سندها به سلول ستونی از بردارهای رشته‌ای واژه‌ها.\n"
        "مثال: c = doc2cell(tokenizedDocument(\"cat dog\"))",
        (1, 1))
    add("doclength", b_doclength,
        "n = doclength(documents)\n"
        "شمار توکن هر سند، بردار ستونی.\n"
        "مثال: n = doclength(tokenizedDocument("
        "[\"cat dog\";\"cat\"]))", (1, 1))
    add("containsWords", b_contains_words,
        "tf = containsWords(documents,words)\n"
        "ماتریس منطقی سند در واژه: tf(i,j) یعنی سند i "
        "واژهٔ j را دارد.\n"
        "مثال: tf = containsWords(tokenizedDocument("
        "\"cat dog\"),\"cat\")", (2, 1))
    add("containsNgrams", b_contains_ngrams,
        "tf = containsNgrams(documents,ngrams)\n"
        "ماتریس منطقی سند در n-gram (هر سطر ngrams یک "
        "n-gram است).\n"
        "مثال: tf = containsNgrams(tokenizedDocument("
        "\"cat dog\"),[\"cat\" \"dog\"])", (2, 1))
    add("tokenDetails", b_token_details,
        "td = tokenDetails(documents)\n"
        "جدول جزئیات توکن با Token و DocumentNumber و Type "
        "و Language؛ ستون‌های بیشتر مستند ساخته نشده‌اند.\n"
        "مثال: td = tokenDetails(tokenizedDocument("
        "\"the cat\"))", (1, 1))
    add("replaceWords", b_replace_words,
        "documents = replaceWords(documents,oldWords,"
        "newWords)\n"
        "جایگزینی واژه‌ها در سند.\n"
        "مثال: d = replaceWords(tokenizedDocument("
        "\"cat dog\"),\"dog\",\"hound\")", (3, 1))
    add("splitSentences", b_split_sentences,
        "s = splitSentences(str)\n"
        "شکستن متن به جمله‌ها؛ آرایهٔ رشتهٔ ستونی. قاعدهٔ "
        "سادهٔ نشانهٔ پایان جمله است و اختصارها را نمی‌شناسد.\n"
        "مثال: s = splitSentences(\"One. Two!\")", (1, 1))
    return S
