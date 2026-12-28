#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives one level up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
"""Step 458 differential fuzzer: Text Analytics Toolbox core.

Three seeds (458458, 2718, 42).  References are independent
implementations of the documented MathWorks contracts and the
published algorithms they rest on (Unicode-style word tokenisation
with the documented complex-token patterns, first-seen vocabulary
bag-of-words / bag-of-n-grams counts, the Porter stemming
algorithm's published example pairs, Levenshtein edit distance,
tf-idf with the documented 'normal' IDF log(N/NT), cosine
similarity, and BM25/BM25+ with the documented IDFWeight formulas).
Nothing here calls the Taraz implementation under test; the Taraz
side is driven only through mr.run_source, with text outputs
encoded numerically (double(...) of joined tokens, count matrices,
table columns) so every element is one compared scalar.
"""
import math
import re
import sys

import numpy as np

import mr

SEEDS = (458458, 2718, 42)

# ---------- independent references ----------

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


def tokenize_ref(text, patterns="all"):
    toks, i, n = [], 0, len(text)
    pats = COMPLEX if patterns == "all" else \
        [p for p in COMPLEX if p[0] in patterns]
    while i < n:
        if text[i].isspace():
            i += 1
            continue
        hit = None
        for _name, rx in pats:
            m = rx.match(text, i)
            if m and (hit is None or
                      m.end() > hit.end()):
                hit = m
        if hit is not None:
            toks.append(hit.group(0))
            i = hit.end()
            continue
        m = WORD_RE.match(text, i)
        toks.append(m.group(0))
        i = m.end()
    return toks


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


def idf_ref(C, weight="normal", corr=0.25):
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
            return np.log(1 + NT.max() / NT)
        if weight == "probabilistic":
            return np.log((N - NT) / NT)
        if weight == "classic-bm25":
            return np.log((N - NT + 0.5) / (NT + 0.5))
        if weight == "textrank":
            base = np.log((N - NT + 0.5) / (NT + 0.5))
            avg = base.mean() if base.size else 0.0
            return np.where(NT <= N / 2, base, corr * avg)
    raise ValueError(weight)


def tfidf_ref(C, tf="raw", idf="normal", corr=0.25):
    if tf == "raw":
        T = C.astype(float)
    elif tf == "binary":
        T = (C > 0).astype(float)
    else:  # log: 1+log(count), zero stays zero
        T = np.where(C > 0, 1 + np.log(np.maximum(C, 1)), 0.0)
    return T * idf_ref(C, idf, corr)


def cosine_ref(C, Q=None, **kw):
    A = tfidf_ref(C, **kw)
    if Q is None:
        B = A
    else:
        # queries encoded on bag vocabulary, bag IDF
        tf = kw.get("tf", "raw")
        if tf == "raw":
            T = Q.astype(float)
        elif tf == "binary":
            T = (Q > 0).astype(float)
        else:
            T = np.where(Q > 0,
                         1 + np.log(np.maximum(Q, 1)), 0.0)
        B = T * idf_ref(C, kw.get("idf", "normal"),
                        kw.get("corr", 0.25))
    na = np.linalg.norm(A, axis=1)
    nb = np.linalg.norm(B, axis=1)
    den = np.outer(na, nb)
    return np.where(den > 0, A @ B.T / np.where(den > 0, den, 1),
                    0.0)


def bm25_ref(C, Q, k=1.2, b=0.75, delta=0.0,
             idf="textrank", corr=0.25):
    # similarities(i,j): document i vs query j; sum over query
    # term occurrences
    N = C.shape[0]
    lens = C.sum(axis=1)
    avg = lens.mean() if N else 0.0
    w = idf_ref(C, idf, corr)
    out = np.zeros((N, Q.shape[0]))
    for i in range(N):
        K = k * (1 - b + b * (lens[i] / avg if avg else 0.0))
        for j in range(Q.shape[0]):
            s = 0.0
            for t in range(C.shape[1]):
                f = C[i, t]
                if f > 0 and Q[j, t] > 0:
                    s += Q[j, t] * w[t] * (
                        f * (k + 1) / (f + K) + delta)
            out[i, j] = s
    return out


def edit_ref(a, b):
    # Levenshtein DP, independent of the implementation
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


# Porter (1980) published example pairs (final stems).
PORTER_PAIRS = [
    ("caresses", "caress"), ("ponies", "poni"), ("ties", "ti"),
    ("caress", "caress"), ("cats", "cat"), ("feed", "feed"),
    ("agreed", "agre"), ("plastered", "plaster"),
    ("bled", "bled"), ("motoring", "motor"), ("sing", "sing"),
    ("conflated", "conflat"), ("troubled", "troubl"),
    ("sized", "size"), ("hopping", "hop"), ("tanned", "tan"),
    ("falling", "fall"), ("hissing", "hiss"),
    ("fizzed", "fizz"), ("failing", "fail"), ("filing", "file"),
    ("happy", "happi"), ("sky", "sky"),
    ("relational", "relat"), ("conditional", "condit"),
    ("rational", "ration"), ("valenci", "valenc"),
    ("hesitanci", "hesit"), ("digitizer", "digit"),
    ("radicalli", "radic"), ("differentli", "differ"),
    ("vileli", "vile"), ("analogousli", "analog"),
    ("vietnamization", "vietnam"), ("predication", "predic"),
    ("operator", "oper"), ("feudalism", "feudal"),
    ("decisiveness", "decis"), ("hopefulness", "hope"),
    ("callousness", "callous"), ("formaliti", "formal"),
    ("sensitiviti", "sensit"), ("sensibiliti", "sensibl"),
    ("triplicate", "triplic"), ("formative", "form"),
    ("formalize", "formal"), ("electriciti", "electr"),
    ("electrical", "electr"), ("hopeful", "hope"),
    ("goodness", "good"), ("revival", "reviv"),
    ("allowance", "allow"), ("inference", "infer"),
    ("airliner", "airlin"), ("gyroscopic", "gyroscop"),
    ("adjustable", "adjust"), ("defensible", "defens"),
    ("irritant", "irrit"), ("replacement", "replac"),
    ("adjustment", "adjust"), ("dependent", "depend"),
    ("adoption", "adopt"), ("homologou", "homolog"),
    ("communism", "commun"), ("activate", "activ"),
    ("angulariti", "angular"), ("homologous", "homolog"),
    ("effective", "effect"), ("bowdlerize", "bowdler"),
    ("probate", "probat"), ("rate", "rate"), ("cease", "ceas"),
    ("controll", "control"), ("roll", "roll"),
    ("running", "run"), ("runs", "run"),
]

STOP_CORE = {"the", "a", "an", "and", "of", "to", "in", "is",
             "it", "for", "on", "as", "are", "was", "with",
             "they", "be", "at", "one", "have", "this", "from",
             "or", "had", "by", "but", "some", "what", "there",
             "we", "can", "out", "other", "were", "all", "your",
             "when", "up", "use", "how", "said", "an", "each",
             "she", "which", "their", "will", "how", "if",
             "will", "way", "many", "then", "them", "would",
             "like", "so", "these", "her", "long", "make",
             "thing", "see", "him", "two", "more", "day",
             "could", "go", "come", "did", "number", "sound",
             "no", "most", "people", "my", "over", "know",
             "water", "than", "call", "first", "who", "may",
             "down", "side", "been", "now", "find", "any",
             "new", "work", "part", "take", "get", "place",
             "made", "live", "where", "after", "back", "little",
             "only", "round", "man", "year", "came", "show",
             "every", "good", "me", "give", "our", "under",
             "name", "very", "through", "just", "form",
             "sentence", "great", "think", "say", "help",
             "low", "line", "differ", "turn", "cause", "much",
             "mean", "before", "move", "right", "boy", "old",
             "too", "same", "tell", "does", "set", "three",
             "want", "air", "well", "also", "play", "small",
             "end", "put", "home", "read", "hand", "port",
             "large", "spell", "add", "even", "land", "here",
             "must", "big", "high", "such", "follow", "act",
             "why", "ask", "men", "change", "went", "light",
             "kind", "off", "need", "house", "picture", "try",
             "us", "again", "animal", "point", "mother",
             "world", "near", "build", "self", "earth",
             "father"}


class Runner:
    def __init__(self):
        self.sections = {}

    def add(self, section, src, expected, tol=1e-8, atol=1e-10):
        st = self.sections.setdefault(section, [0, 0, 0])
        st[0] += 1
        if expected == "error":
            st[1] += 1
            try:
                mr.run_source(src)
                st[2] += 1
            except mr.EvalError as e:
                if "تعریف‌نشده" in str(e):
                    st[2] += 1
            except Exception:
                st[2] += 1
            return
        elems = sum(int(np.asarray(e).size) for e in expected)
        st[1] += elems
        try:
            env = mr.run_source(src).env
        except Exception:
            st[2] += elems
            return
        for i, exp in enumerate(expected):
            exp = np.asarray(exp, dtype=float)
            got = env.get(f"o{i + 1}")
            if got is None:
                st[2] += exp.size
                continue
            got = np.asarray(got, dtype=float)
            if got.shape != exp.shape:
                if getattr(self, "shown", 0) < 8:
                    self.shown = getattr(self, "shown", 0) + 1
                    print("SHAPE", section, "o", i + 1,
                          got.shape, exp.shape, src[:160])
                st[2] += exp.size
                continue
            bad = ~np.isclose(got, exp, rtol=tol, atol=atol,
                              equal_nan=True)
            if bad.any() and getattr(self, "shown", 0) < 8:
                self.shown = getattr(self, "shown", 0) + 1
                idx = np.argwhere(bad)[:4]
                print("MISMATCH", section, "o", i + 1,
                      [(tuple(j), float(got[tuple(j)]),
                        float(exp[tuple(j)])) for j in idx],
                      src[:200])
            st[2] += int(bad.sum())

    def report(self):
        tot = [0, 0, 0]
        for name in sorted(self.sections):
            c, e, m = self.sections[name]
            print(f"{name:16s} cases={c:4d} elems={e:6d} "
                  f"mismatch={m:6d}")
            tot[0] += c; tot[1] += e; tot[2] += m
        print(f"{'TOTAL':16s} cases={tot[0]:4d} "
              f"elems={tot[1]:6d} mismatch={tot[2]:6d}")
        return tot


def codes(s):
    return np.array([[ord(c) for c in "#" + s]], float)


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '""') + '"'


def str_array(texts):
    return "[" + ";".join(q(t) for t in texts) + "]"


def enc_docs(var, docs):
    parts = " '|' ".join(
        f"strjoin(cellstr({var}.Documents{{{i + 1}}}),' ')"
        for i in range(len(docs))) or "''"
    return f"double(['#' {parts}]);"


def docs_text(docs):
    return "|".join(" ".join(d) for d in docs)


WORDS = ("cat dog fox bird fish tree rock sun moon star river "
         "lake hill road town book song wind rain snow fire "
         "earth water light dark quick lazy brown fast slow "
         "happy sad big small red blue green").split()


def rand_docs(rng, ndocs, lo=2, hi=9):
    return [[str(rng.choice(WORDS))
             for _ in range(int(rng.integers(lo, hi)))]
            for _ in range(ndocs)]


def run():
    R = Runner()
    for seed in SEEDS:
        rng = np.random.default_rng(seed)

        # ---- tokenize ----
        texts = [
            "an example of a short sentence",
            "Learn how to analyze text in #MATLAB! :-D see "
            "https://www.mathworks.com/help/",
            "Hello, world! It's 3.14 or 42.",
            "mail me at user@domain.com or @MathWorks now",
            "don't stop believin' in well-known facts...",
            "price $5.50 (approx.) -- really?!",
        ]
        for t in texts:
            docs = [tokenize_ref(t)]
            R.add("tokenize",
                  f"d=tokenizedDocument({q(t)});"
                  f"o1={enc_docs('d', docs)}"
                  f"o2=double(['#' strjoin(cellstr("
                  f"d.Vocabulary),'|')]);"
                  f"o3=[d.NumDocuments doclength(d)];",
                  [codes(docs_text(docs)),
                   codes("|".join(vocab_of(docs))),
                   np.array([[1, len(docs[0])]], float)])
        # documented DetectPatterns example: 24 tokens
        t = texts[1]
        docs = [tokenize_ref(t, patterns={"hashtag"})]
        R.add("tokenize",
              f"d=tokenizedDocument({q(t)},'DetectPatterns',"
              f"'hashtag');o1={enc_docs('d', docs)}"
              f"o2=doclength(d);",
              [codes(docs_text(docs)),
               np.array([[24.0]])])
        # array input + TokenizeMethod none + custom tokens
        docs = rand_docs(rng, 4)
        src_texts = [" ".join(d) for d in docs]
        R.add("tokenize",
              f"d=tokenizedDocument({str_array(src_texts)});"
              f"o1={enc_docs('d', docs)}"
              f"o2=doclength(d);"
              f"o3=double(['#' strjoin(cellstr("
              f"d.Vocabulary),'|')]);",
              [codes(docs_text(docs)),
               np.array([[len(d)] for d in docs], float),
               codes("|".join(vocab_of(docs)))])
        words = docs[0]
        R.add("tokenize",
              "d=tokenizedDocument([" +
              " ".join(q(w) for w in words) +
              "],'TokenizeMethod','none');"
              f"o1={enc_docs('d', [words])}o2=doclength(d);",
              [codes(docs_text([words])),
               np.array([[len(words)]], float)])
        ct = [tokenize_ref("I love C++ and C# code")]
        # custom tokens C++ / C# stay whole (documented example)
        ct = [["I", "love", "C++", "and", "C#", "code"]]
        R.add("tokenize",
              'd=tokenizedDocument("I love C++ and C# code",'
              "'CustomTokens',[\"C++\" \"C#\"]);"
              f"o1={enc_docs('d', ct)}o2=doclength(d);",
              [codes(docs_text(ct)), np.array([[6.0]])])
        R.add("tokenize",
              "d=tokenizedDocument();o1=[d.NumDocuments "
              "doclength(d) numel(d.Vocabulary)];",
              [np.array([[1, 0, 0]], float)])

        # ---- preprocess ----
        docs = rand_docs(rng, 4)
        src = str_array([" ".join(d) for d in docs])
        # removeWords / short / long / replace / contains
        drop = {docs[0][0], "cat"}
        exp = [[w for w in d if w not in drop] for d in docs]
        R.add("preprocess",
              f"d=tokenizedDocument({src});"
              f"e=removeWords(d,[{q(docs[0][0])} \"cat\"]);"
              f"o1={enc_docs('e', exp)}o2=doclength(e);",
              [codes(docs_text(exp)),
               np.array([[len(d)] for d in exp], float)])
        for fn, keep in (("removeShortWords(d,3)",
                          lambda w: len(w) > 3),
                         ("removeLongWords(d,4)",
                          lambda w: len(w) < 4)):
            exp = [[w for w in d if keep(w)] for d in docs]
            R.add("preprocess",
                  f"d=tokenizedDocument({src});e={fn};"
                  f"o1={enc_docs('e', exp)}o2=doclength(e);",
                  [codes(docs_text(exp)),
                   np.array([[len(d)] for d in exp], float)])
        exp = [["hound" if w == "dog" else w for w in d]
               for d in docs]
        R.add("preprocess",
              f"d=tokenizedDocument({src});"
              "e=replaceWords(d,\"dog\",\"hound\");"
              f"o1={enc_docs('e', exp)}",
              [codes(docs_text(exp))])
        probe = ["cat", "dog", "zebra", docs[1][0]]
        exp = np.array([[float(w in d) for w in probe]
                        for d in docs])
        R.add("preprocess",
              f"d=tokenizedDocument({src});"
              "o1=double(containsWords(d,[" +
              " ".join(q(w) for w in probe) + "]));",
              [exp])
        # joinWords / doc2cell
        R.add("preprocess",
              f"d=tokenizedDocument({src});"
              "o1=double(['#' char(join(joinWords(d),'|'))]);"
              "c=doc2cell(d);"
              "o2=double(['#' strjoin(cellstr(c{1}),' ')]);",
              [codes("|".join(" ".join(d) for d in docs)),
               codes(" ".join(docs[0]))])
        # erasePunctuation: documents and text
        t = "Hello, world! It's fine."
        exp = [[w for w in tokenize_ref(t)
                if any(c.isalnum() for c in w)]]
        R.add("preprocess",
              f"d=erasePunctuation(tokenizedDocument({q(t)}));"
              f"o1={enc_docs('d', exp)}",
              [codes(docs_text(exp))])
        R.add("preprocess",
              "o1=double(['#' erasePunctuation("
              "'Hello, world!')]);",
              [codes("Hello world")])
        # removeStopWords documented example
        exp = [["example", "short", "sentence"],
               ["second", "short", "sentence"]]
        R.add("preprocess",
              'd=tokenizedDocument(["an example of a short '
              'sentence";"a second short sentence"]);'
              "e=removeStopWords(d);"
              f"o1={enc_docs('e', exp)}o2=doclength(e);",
              [codes(docs_text(exp)),
               np.array([[3.0], [3.0]])])
        # stopWords contains the core list, is a string vector
        R.add("preprocess",
              "w=stopWords();o1=[double(numel(w)>50) "
              "double(any(strcmp(w,'the'))) "
              "double(any(strcmp(w,'and'))) "
              "double(any(strcmp(w,'of'))) "
              "double(any(strcmp(w,'zebra')))];",
              [np.array([[1, 1, 1, 1, 0]], float)])
        # normalizeWords: Porter published pairs
        srcw = "[" + " ".join(q(w) for w, _ in PORTER_PAIRS) \
            + "]"
        R.add("preprocess",
              f"o1=double(['#' char(join(normalizeWords("
              f"{srcw}),'|'))]);",
              [codes("|".join(s for _, s in PORTER_PAIRS))])
        # splitSentences
        R.add("preprocess",
              'o1=double([\'#\' char(join(splitSentences('
              '"One here. Two there! Three? Four"),\'|\'))]);',
              [codes("One here.|Two there!|Three?|Four")])
        # tokenDetails
        t = "the cat, sat"
        toks = tokenize_ref(t)
        types = ["letters" if w.isalpha() else "punctuation"
                 for w in toks]
        R.add("preprocess",
              f"td=tokenDetails(tokenizedDocument({q(t)}));"
              "o1=td.DocumentNumber;"
              "o2=double(['#' char(join(td.Token,'|'))]);"
              "o3=double(['#' char(join(td.Type,'|'))]);",
              [np.ones((len(toks), 1)),
               codes("|".join(toks)), codes("|".join(types))])

        # ---- bag of words ----
        docs = rand_docs(rng, 5)
        src = str_array([" ".join(d) for d in docs])
        vocab = vocab_of(docs)
        C = counts_of(docs, vocab)
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "o1=b.Counts;o2=double(['#' strjoin(cellstr("
              "b.Vocabulary),'|')]);"
              "o3=[b.NumWords b.NumDocuments];",
              [C, codes("|".join(vocab)),
               np.array([[len(vocab), len(docs)]], float)])
        # addDocument / removeDocument / infrequent / empty
        new = rand_docs(rng, 2)
        docs2 = docs + new
        vocab2 = vocab_of(docs2)
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "b=addDocument(b,tokenizedDocument(" +
              str_array([" ".join(d) for d in new]) + "));"
              "o1=b.Counts;o2=double(['#' strjoin(cellstr("
              "b.Vocabulary),'|')]);"
              "o3=[b.NumWords b.NumDocuments];",
              [counts_of(docs2, vocab2),
               codes("|".join(vocab2)),
               np.array([[len(vocab2), len(docs2)]], float)])
        keep_docs = [d for i, d in enumerate(docs)
                     if i not in (1, 3)]
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "b=removeDocument(b,[2 4]);o1=b.Counts;"
              "o2=[b.NumWords b.NumDocuments];",
              [counts_of(keep_docs, vocab),
               np.array([[len(vocab), len(keep_docs)]],
                        float)])
        tot = C.sum(axis=0)
        keep = tot > 2
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "b=removeInfrequentWords(b,2);o1=b.Counts;"
              "o2=double(['#' strjoin(cellstr("
              "b.Vocabulary),'|')]);o3=b.NumWords;",
              [C[:, keep],
               codes("|".join(np.array(vocab)[keep])),
               np.array([[int(keep.sum())]], float)])
        docs3 = [docs[0], [], docs[1], []]
        src3 = str_array([" ".join(d) for d in docs3])
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src3}));"
              "[b,idx]=removeEmptyDocuments(b);o1=b.Counts;"
              "o2=idx;o3=b.NumDocuments;",
              [counts_of([docs[0], docs[1]],
                         vocab_of(docs3)),
               np.array([[2.0], [4.0]]),
               np.array([[2.0]])])
        # removeWords / short on bag; topkwords
        drop = {"cat", docs[0][0]}
        keep = np.array([w not in drop for w in vocab])
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              f"b=removeWords(b,[\"cat\" {q(docs[0][0])}]);"
              "o1=b.Counts;o2=b.NumWords;",
              [C[:, keep], np.array([[int(keep.sum())]],
                                     float)])
        order = sorted(range(len(vocab)),
                       key=lambda j: (-tot[j], j))[:5]
        R.add("bag",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "t=topkwords(b);o1=t.Count;"
              "o2=double(['#' char(join(t.Word,'|'))]);",
              [tot[order].reshape(-1, 1),
               codes("|".join(vocab[j] for j in order))])
        R.add("bag",
              "b=bagOfWords();o1=[b.NumWords b.NumDocuments "
              "numel(b.Vocabulary)];",
              [np.array([[0, 0, 0]], float)])
        # bag from word row (documented single-document form)
        words = docs[0]
        R.add("bag",
              "b=bagOfWords([" +
              " ".join(q(w) for w in words) + "]);"
              "o1=b.Counts;o2=b.NumDocuments;",
              [counts_of([words], vocab_of([words])),
               np.array([[1.0]])])

        # ---- bag of n-grams ----
        for lengths in ([2], [1, 2], [2, 3]):
            grams, GC = ngrams_of(docs, lengths)
            R.add("ngrams",
                  f"b=bagOfNgrams(tokenizedDocument({src}),"
                  f"'NgramLengths',[{ ' '.join(map(str, lengths))}]);"
                  "o1=b.Counts;"
                  "o2=[b.NumNgrams b.NumDocuments];"
                  "o3=b.NgramLengths;",
                  [GC,
                   np.array([[len(grams), len(docs)]],
                            float),
                   np.array([lengths], float)])
            # n-gram text via topkngrams full list
            totg = GC.sum(axis=0)
            order = sorted(range(len(grams)),
                           key=lambda j: (-totg[j], j))
            R.add("ngrams",
                  f"b=bagOfNgrams(tokenizedDocument({src}),"
                  f"'NgramLengths',[{ ' '.join(map(str, lengths))}]);"
                  f"t=topkngrams(b,{len(grams)});o1=t.Count;"
                  "o2=double(['#' char(join(t.Ngram,'|'))]);"
                  "o3=t.NgramLength;",
                  [totg[order].reshape(-1, 1),
                   codes("|".join(" ".join(grams[j])
                                  for j in order)),
                   np.array([[len(grams[j])]
                             for j in order], float)])
        grams, GC = ngrams_of(docs, [2])
        totg = GC.sum(axis=0)
        keep = totg > 1
        R.add("ngrams",
              f"b=bagOfNgrams(tokenizedDocument({src}));"
              "b=removeInfrequentNgrams(b,1);o1=b.Counts;"
              "o2=b.NumNgrams;",
              [GC[:, keep],
               np.array([[int(keep.sum())]], float)])
        if grams:
            g0 = grams[0]
            keep = np.array([g != g0 for g in grams])
            R.add("ngrams",
                  f"b=bagOfNgrams(tokenizedDocument({src}));"
                  "b=removeNgrams(b,[" +
                  " ".join(q(w) for w in g0) + "]);"
                  "o1=b.Counts;o2=b.NumNgrams;",
                  [GC[:, keep],
                   np.array([[int(keep.sum())]], float)])
        probe_g = [grams[0], ("zebra", "cat")] if grams \
            else [("cat", "dog")]
        exp = np.array(
            [[float(any(tuple(d[s:s + len(g)]) == g
                        for s in range(len(d) - len(g) + 1)))
              for g in probe_g] for d in docs])
        R.add("ngrams",
              f"d=tokenizedDocument({src});"
              "o1=double(containsNgrams(d,[" +
              ";".join(" ".join(q(w) for w in g)
                       for g in probe_g) + "]));",
              [exp])

        # ---- similarity ----
        R.add("similarity",
              f"d=tokenizedDocument({src});"
              "o1=full(cosineSimilarity(d));",
              [cosine_ref(C)], tol=1e-9, atol=1e-12)
        queries = rand_docs(rng, 3)
        Q = counts_of(queries, vocab)
        qsrc = str_array([" ".join(d) for d in queries])
        R.add("similarity",
              f"b=bagOfWords(tokenizedDocument({src}));"
              f"q=tokenizedDocument({qsrc});"
              "o1=full(cosineSimilarity(b,q));",
              [cosine_ref(C, Q)], tol=1e-9, atol=1e-12)
        R.add("similarity",
              f"d=tokenizedDocument({src});"
              "o1=full(cosineSimilarity(d,'TFWeight',"
              "'binary','IDFWeight','smooth'));",
              [cosine_ref(C, tf="binary", idf="smooth")],
              tol=1e-9, atol=1e-12)
        M = rng.integers(0, 4, size=(4, 6)).astype(float)
        msrc = "[" + ";".join(
            " ".join(str(int(x)) for x in row) for row in M) \
            + "]"
        na = np.linalg.norm(M, axis=1)
        exp = (M @ M.T) / np.outer(na, na)
        R.add("similarity",
              f"o1=full(cosineSimilarity({msrc}));",
              [exp], tol=1e-9, atol=1e-12)
        R.add("similarity",
              f"d=tokenizedDocument({src});"
              f"q=tokenizedDocument({qsrc});"
              "o1=full(bm25Similarity(d,q));",
              [bm25_ref(C, Q)], tol=1e-9, atol=1e-12)
        R.add("similarity",
              f"b=bagOfWords(tokenizedDocument({src}));"
              "o1=full(bm25Similarity(b,'IDFWeight',"
              "'classic-bm25','TFScaling',1.5,"
              "'DocumentLengthScaling',0.5,"
              "'DocumentLengthCorrection',1));",
              [bm25_ref(C, C, k=1.5, b=0.5, delta=1.0,
                        idf="classic-bm25")],
              tol=1e-9, atol=1e-12)
        # documented fox example: order of similarities
        fox = ["the quick brown fox jumped over the lazy dog",
               "the fast brown fox jumped over the lazy dog",
               "the lazy dog sat there and did nothing",
               "the other animals sat there watching"]
        fdocs = [tokenize_ref(t) for t in fox]
        fvocab = vocab_of(fdocs)
        fC = counts_of(fdocs, fvocab)
        R.add("similarity",
              f"d=tokenizedDocument({str_array(fox)});"
              "o1=full(cosineSimilarity(d));"
              "o2=full(bm25Similarity(d));",
              [cosine_ref(fC), bm25_ref(fC, fC)],
              tol=1e-9, atol=1e-12)

        # ---- edit distance + html text ----
        pairs = [("kitten", "sitting"), ("flaw", "lawn"),
                 ("", "abc"), ("abc", "abc"),
                 (str(rng.choice(WORDS)),
                  str(rng.choice(WORDS)))]
        for a, b in pairs:
            R.add("edit_html",
                  f"o1=editDistance({q(a)},{q(b)});",
                  [np.array([[edit_ref(a, b)]], float)])
        R.add("edit_html",
              "o1=double(['#' eraseTags("
              "'<p>Hello <b>world</b></p>')]);"
              "o2=double(['#' eraseURLs("
              "'see https://example.com/x now please')]);"
              "o3=double(['#' decodeHTMLEntities("
              "'Fish &amp; Chips &lt;tag&gt; &#65;&#x42;')]);",
              [codes("Hello world"),
               codes("see  now please"),
               codes("Fish & Chips <tag> AB")])

        # ---- invalid ----
        bad = [
            "o1=tokenizedDocument(42);",
            "o1=tokenizedDocument('hi','TokenizeMethod',"
            "'bogus');",
            "o1=tokenizedDocument('hi','Language','ja');",
            "o1=tokenizedDocument('hi','Bogus',1);",
            "o1=bagOfWords(42);",
            "o1=bagOfNgrams(tokenizedDocument('a b'),"
            "'NgramLengths',0);",
            "o1=bagOfNgrams(tokenizedDocument('a b'),"
            "'NgramLengths',1.5);",
            "b=bagOfWords(tokenizedDocument('a b')); "
            "o1=removeDocument(b,5);",
            "b=bagOfWords(tokenizedDocument('a b')); "
            "o1=removeInfrequentWords(b,-1);",
            "d=tokenizedDocument('a b'); "
            "o1=removeShortWords(d,0);",
            "d=tokenizedDocument('a b'); "
            "o1=removeLongWords(d,-2);",
            "o1=normalizeWords('running','Style','lemma',"
            "'Language','ja');",
            "o1=cosineSimilarity(tokenizedDocument('a b'),"
            "'IDFWeight','bogus');",
            "o1=bm25Similarity(tokenizedDocument('a b'),"
            "'TFScaling',-1);",
            "o1=bm25Similarity(tokenizedDocument('a b'),"
            "'DocumentLengthScaling',2);",
            "o1=editDistance(42,'abc');",
            "o1=erasePunctuation(42);",
            "b=bagOfWords(tokenizedDocument('a b')); "
            "o1=topkwords(b,0);",
            "o1=stopWords('ja');",
            "d=tokenizedDocument('a b'); "
            "o1=containsWords(d,42);",
        ]
        for src_bad in bad:
            R.add("invalid", src_bad, "error")

    return R.report()


if __name__ == "__main__":
    tot = run()
    sys.exit(0 if tot[2] == 0 else 1)
