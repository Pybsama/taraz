#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 458 Text Analytics Toolbox core fuzz (Lane 2).

Differential fuzz (three seeds 458458, 2718, 42): 225 cases,
13,514 elements vs the documented MathWorks contract and
independent references in fuzz_458.py (complex-token
tokenisation with the documented 11/24-token examples,
first-seen vocabulary counts, tf-idf 'normal' IDF log(N/NT),
cosine and BM25/BM25+ formulas with the documented IDFWeight
set, Porter 1980 published stem pairs, Levenshtein DP).
13,514 mismatched before (all 32 names absent), 0 after adding
the 32 names in ext_fuzz458.py.  bagOfWord, tokenizeDocument
and wordFrequency are not documented Text Analytics functions
and were rejected (exist stays 0).  D1-D6 were catalogued in fuzz458-fa.md and closed in step
461 (ext_compat461.py): struct dispatch, 30 of 32 documented
neighbours (addDependencyDetails and fastTextWordEmbedding
need support packages and stay absent), bare constructor
names, English lemma, tokenDetails LineNumber and
abbreviation-aware splitSentences, and sparse similarity
outputs.  The D-tests below now assert the closed state.
"""
import math
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


NAMES = ("tokenizedDocument bagOfWords bagOfNgrams "
         "addDocument removeDocument removeInfrequentWords "
         "removeInfrequentNgrams removeNgrams "
         "removeEmptyDocuments removeWords removeShortWords "
         "removeLongWords removeStopWords stopWords "
         "normalizeWords erasePunctuation eraseTags "
         "eraseURLs decodeHTMLEntities topkwords "
         "topkngrams cosineSimilarity bm25Similarity "
         "editDistance joinWords doc2cell doclength "
         "containsWords containsNgrams tokenDetails "
         "replaceWords splitSentences").split()

NEIGHBOURS = ("context docfun correctSpelling "
              "addSentenceDetails addTypeDetails "
              "addPartOfSpeechDetails addEntityDetails "
              "addLemmaDetails addDependencyDetails "
              "addLanguageDetails abbreviations "
              "topLevelDomains corpusLanguage "
              "bleuEvaluationScore rougeEvaluationScore "
              "rakeKeywords extractSummary textrankScores "
              "ldaModel fitlda fitlsa trainWordEmbedding "
              "readWordEmbedding fastTextWordEmbedding "
              "wordEmbedding extractFileText htmlTree "
              "wordcloud textscatter editDistanceSearcher "
              "replaceNgrams wordCloudCounts").split()


class TestNewNames458(unittest.TestCase):
    def test_exist_all_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += ("x=exist('bagOfWord');"
                "y=exist('tokenizeDocument');"
                "z=exist('wordFrequency');")
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(NAMES))],
            [5] * len(NAMES))
        # rejected: not documented Text Analytics functions
        self.assertEqual(
            [e[k][0, 0] for k in "xyz"], [0, 0, 0])

    def test_tokenize_documented(self):
        e = env(
            's="Learn how to analyze text in #MATLAB! :-D '
            'see https://www.mathworks.com/help/";'
            "d=tokenizedDocument(s);o1=doclength(d);"
            "d2=tokenizedDocument(s,'DetectPatterns',"
            "'hashtag');o2=doclength(d2);"
            "d3=tokenizedDocument([\"an example of a short "
            "sentence\";\"a second short sentence\"]);"
            "o3=doclength(d3);o4=d3.NumDocuments;")
        np.testing.assert_allclose(arr(e, "o1"), [[11]])
        np.testing.assert_allclose(arr(e, "o2"), [[24]])
        np.testing.assert_allclose(arr(e, "o3"),
                                   [[6], [4]])
        np.testing.assert_allclose(arr(e, "o4"), [[2]])

    def test_remove_stop_words_documented(self):
        e = env(
            'd=tokenizedDocument(["an example of a short '
            'sentence";"a second short sentence"]);'
            "e=removeStopWords(d);o1=doclength(e);"
            "s=joinWords(e);a=s(1);b=s(2);")
        np.testing.assert_allclose(arr(e, "o1"),
                                   [[3], [3]])
        self.assertEqual(e["a"].data[0][0],
                         "example short sentence")
        self.assertEqual(e["b"].data[0][0],
                         "second short sentence")

    def test_bag_counts_and_vocab_order(self):
        e = env(
            'b=bagOfWords(tokenizedDocument('
            '["cat dog cat";"dog fish"]));'
            "o1=b.Counts;o2=[b.NumWords b.NumDocuments];"
            "v=b.Vocabulary;")
        np.testing.assert_allclose(
            arr(e, "o1"), [[2, 1, 0], [0, 1, 1]])
        np.testing.assert_allclose(arr(e, "o2"), [[3, 2]])
        self.assertEqual(e["v"].data[0],
                         ["cat", "dog", "fish"])

    def test_ngrams_and_topk(self):
        e = env(
            'b=bagOfNgrams(tokenizedDocument('
            '"cat dog cat dog"));'
            "o1=[b.NumNgrams b.NumDocuments];"
            "t=topkngrams(b,2);o2=t.Count;"
            "w=bagOfWords(tokenizedDocument("
            '"cat dog cat"));t2=topkwords(w,1);'
            "o3=t2.Count;top=t2.Word;")
        np.testing.assert_allclose(arr(e, "o1"), [[2, 1]])
        np.testing.assert_allclose(arr(e, "o2"),
                                   [[2], [1]])
        np.testing.assert_allclose(arr(e, "o3"), [[2]])
        self.assertEqual(e["top"].data[0][0], "cat")

    def test_cosine_tfidf_anchor(self):
        # idf: cat log(2/2)=0, dog/fish log(2/1); the two
        # documents share only the zero-idf word
        e = env(
            'o1=full(cosineSimilarity(tokenizedDocument('
            '["cat dog";"cat fish"])));'
            'o2=full(cosineSimilarity(tokenizedDocument('
            '["cat dog";"cat fish";"fish fish"])));')
        np.testing.assert_allclose(
            arr(e, "o1"), [[1, 0], [0, 1]], atol=1e-12)
        # idf cat=fish=log(3/2), dog=log(3); rows 1 and 2
        # share only cat
        a, b = math.log(3 / 2), math.log(3)
        self.assertAlmostEqual(
            arr(e, "o2")[0, 1],
            a * a / (math.hypot(a, b) * math.hypot(a, a)),
            places=12)

    def test_bm25_hand_value(self):
        # one document, query = itself, classic-bm25 idf:
        # N=1, NT=1 -> log(0.5/1.5); f=1, K=k=1.2 (avg len)
        # sat = 2.2/2.2 = 1 per word, two words
        e = env(
            'o1=full(bm25Similarity(tokenizedDocument('
            '"cat dog"),\'IDFWeight\',\'classic-bm25\'));')
        self.assertAlmostEqual(
            arr(e, "o1")[0, 0],
            2 * math.log(0.5 / 1.5), places=12)

    def test_porter_and_edit(self):
        e = env(
            'w=normalizeWords(["caresses" "ponies" '
            '"relational" "running" "sky"]);'
            "o1=editDistance('kitten','sitting');"
            "o2=editDistance('flaw','lawn');")
        self.assertEqual(
            e["w"].data[0],
            ["caress", "poni", "relat", "run", "sky"])
        np.testing.assert_allclose(arr(e, "o1"), [[3]])
        np.testing.assert_allclose(arr(e, "o2"), [[2]])

    def test_text_cleaning(self):
        e = env(
            "a=erasePunctuation('Hello, world!');"
            "b=eraseTags('<p>Hello <b>world</b></p>');"
            "c=decodeHTMLEntities('Fish &amp; Chips');"
            "s=splitSentences(\"One. Two!\");"
            "o1=numel(s);")
        self.assertEqual(e["a"], "Hello world")
        self.assertEqual(e["b"], "Hello world")
        self.assertEqual(e["c"], "Fish & Chips")
        np.testing.assert_allclose(arr(e, "o1"), [[2]])

    def test_invalid_raises_evalerror(self):
        for src in ("o=tokenizedDocument(42);",
                    "o=bagOfNgrams(tokenizedDocument('a b'),"
                    "'NgramLengths',0);",
                    "o=normalizeWords('running','Language',"
                    "'ja');",
                    "o=bm25Similarity(tokenizedDocument("
                    "'a b'),'TFScaling',-1);",
                    "o=editDistance(42,'abc');"):
            with self.assertRaises(mr.EvalError) as cm:
                mr.run_source(src)
            self.assertNotIn("تعریف‌نشده", str(cm.exception))

    # ---- D1-D6, closed in step 461 ----

    def test_d1_struct_dispatch(self):
        # documented tfidf(bag), closed in step 461
        e = env(
            'b=bagOfWords(tokenizedDocument('
            '["cat dog";"cat fish"]));o=tfidf(b);'
            "o1=o(1,2);")
        self.assertAlmostEqual(arr(e, "o1")[0, 0],
                               math.log(2), places=12)

    def test_d2_documented_neighbours_absent(self):
        # step 461 built 30; addDependencyDetails (UDify
        # support package) and fastTextWordEmbedding
        # (fastText support package) stay absent
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NEIGHBOURS))
        e = env(src)
        absent = {"addDependencyDetails",
                  "fastTextWordEmbedding"}
        self.assertEqual(
            [e[f"a{i}"][0, 0]
             for i in range(len(NEIGHBOURS))],
            [0 if n in absent else 5 for n in NEIGHBOURS])

    def test_d3_bare_constructor_names(self):
        # documented bare names, closed in step 461
        e = env("d=tokenizedDocument;o=d.NumDocuments;")
        np.testing.assert_allclose(arr(e, "o"), [[1]])

    def test_d4_lemma_and_languages(self):
        e = env("o=normalizeWords('running','Style',"
                "'lemma');")
        self.assertEqual(e["o"], "run")

    def test_d5_token_details_columns(self):
        e = env('td=tokenDetails(tokenizedDocument('
                '"the cat"));o=td.LineNumber;')
        np.testing.assert_allclose(arr(e, "o"),
                                   [[1], [1]])

    def test_d6_sparse_outputs(self):
        e = env(
            'o=issparse(cosineSimilarity('
            'tokenizedDocument(["cat dog";"cat"])));')
        self.assertTrue(bool(arr(e, "o")[0, 0]))


if __name__ == "__main__":
    unittest.main()
