#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 461 (Lane 1): closing D1-D6 of the Text
Analytics fuzz (fuzz458-fa.md) against the documented
MathWorks contract.

D1 tfidf/encode/lower/upper/string/join dispatch on the
document/bag structs (tfidf sonnet anchor log(154/4) =
3.6507, sparse output); non-document inputs still reach the
original builtins.  D2 30 documented neighbours built;
addDependencyDetails and fastTextWordEmbedding stay absent
(support packages).  D3 bare tokenizedDocument/stopWords.
D4 English lemma (documented building example, with and
without part-of-speech details).  D5 tokenDetails
LineNumber/SentenceNumber/PartOfSpeech columns and
abbreviation-aware splitSentences (Dr. Smith is one
sentence; the four documented Usage behaviours).  D6 sparse
cosine/bm25/tfidf/encode outputs.  Documented numeric
anchors: ROUGE 0.8889 and 0.5000, BLEU identity 1,
correctSpelling documented example.
"""
import math
import os
import tempfile
import unittest

import numpy as np

import mr


def env(src):
    return mr.run_source(src).env


def arr(e, name):
    return np.asarray(e[name], dtype=float)


BUILT = ("context docfun correctSpelling addSentenceDetails "
         "addTypeDetails addPartOfSpeechDetails "
         "addEntityDetails addLemmaDetails addLanguageDetails "
         "abbreviations topLevelDomains corpusLanguage "
         "bleuEvaluationScore rougeEvaluationScore "
         "rakeKeywords extractSummary textrankScores "
         "ldaModel fitlda fitlsa trainWordEmbedding "
         "readWordEmbedding wordEmbedding extractFileText "
         "htmlTree wordcloud textscatter "
         "editDistanceSearcher replaceNgrams "
         "wordCloudCounts").split()


class TestD1Dispatch(unittest.TestCase):
    def test_tfidf_bag_and_sparse(self):
        e = env(
            'b=bagOfWords(tokenizedDocument('
            '["cat dog";"cat fish"]));'
            "o=full(tfidf(b));p=issparse(tfidf(b));")
        # idf cat log(2/2)=0, dog/fish log(2)
        np.testing.assert_allclose(
            arr(e, "o"),
            [[0, math.log(2), 0], [0, 0, math.log(2)]],
            atol=1e-12)
        self.assertTrue(bool(arr(e, "p")[0, 0]))

    def test_tfidf_documents_and_options(self):
        e = env(
            'b=bagOfWords(tokenizedDocument('
            '["cat dog";"cat fish";"cat bird";"cat bee"]));'
            "o=full(tfidf(b,tokenizedDocument('dog dog'),"
            "'TFWeight','binary'));"
            "q=full(tfidf(b,'IDFWeight','unary',"
            "'DocumentsIn','columns'));")
        # dog in 1 of 4 docs: log(4/1), binary tf
        self.assertAlmostEqual(arr(e, "o")[0, 1],
                               math.log(4), places=12)
        self.assertEqual(arr(e, "q").shape, (5, 4))

    def test_encode_lower_upper_string_join(self):
        e = env(
            "b=bagOfWords(tokenizedDocument('cat dog'));"
            "o=full(encode(b,tokenizedDocument('cat fish')));"
            "p=issparse(encode(b,tokenizedDocument('cat')));"
            "d=lower(tokenizedDocument('Cat Dog'));"
            "s=joinWords(d);a=s(1);"
            "u=upper(tokenizedDocument('cat'));"
            "t=joinWords(u);c=t(1);"
            'g=string(tokenizedDocument(["cat dog";"fish"]));' 
            "j=join(b,bagOfWords(tokenizedDocument("
            "'dog fish')));o2=j.Counts;v=j.Vocabulary;")
        np.testing.assert_allclose(arr(e, "o"), [[1, 0]])
        self.assertTrue(bool(arr(e, "p")[0, 0]))
        self.assertEqual(e["a"].data[0][0], "cat dog")
        self.assertEqual(e["c"].data[0][0], "CAT")
        self.assertEqual(e["g"].data,
                         [["cat dog"], ["fish"]])
        np.testing.assert_allclose(
            arr(e, "o2"), [[1, 1, 0], [0, 1, 1]])
        self.assertEqual(e["v"].data[0],
                         ["cat", "dog", "fish"])

    def test_originals_still_reachable(self):
        e = env("a=lower('CAT');b=upper('cat');"
                "c=join([\"a\" \"b\"],'-');"
                "o=encode([1 0 0 1],7,4,'hamming/binary');")
        self.assertEqual(e["a"], "cat")
        self.assertEqual(e["b"], "CAT")
        self.assertEqual(arr(e, "o").shape, (1, 7))


class TestD2Neighbours(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(BUILT))
        src += ("x=exist('addDependencyDetails');"
                "y=exist('fastTextWordEmbedding');")
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(BUILT))],
            [5] * len(BUILT))
        self.assertEqual([e[k][0, 0] for k in "xy"], [0, 0])

    def test_context_docfun(self):
        e = env(
            't=context(tokenizedDocument('
            '["the cat sat";"a dog and a cat"]),"cat",2);'
            "o=t.Document;c=t.Context;"
            "d=docfun(@(w) upper(w),"
            "tokenizedDocument('cat dog'));"
            "s=joinWords(d);a=s(1);")
        np.testing.assert_allclose(arr(e, "o"), [[1], [2]])
        self.assertEqual(e["c"].data[0][0], "the cat sat")
        self.assertEqual(e["a"].data[0][0], "CAT DOG")

    def test_correct_spelling_documented(self):
        e = env(
            'd=correctSpelling(tokenizedDocument(['
            '"A documnent containing some misspelled '
            'worrds.";"Another documnent cntaining '
            'typos."]));s=joinWords(d);a=s(1);b=s(2);')
        self.assertEqual(
            e["a"].data[0][0],
            "A document containing some misspelled words .")
        self.assertEqual(
            e["b"].data[0][0],
            "Another document containing typos .")

    def test_abbreviations_tld_corpus(self):
        e = env(
            "t=abbreviations;o=numel(t.Abbreviation);"
            "j=abbreviations('Language','ja');"
            "p=numel(j.Abbreviation);"
            "d=topLevelDomains;"
            "l=corpusLanguage('the cat and the dog');"
            "g=corpusLanguage('der Hund und die Katze');")
        self.assertGreater(arr(e, "o")[0, 0], 20)
        self.assertEqual(arr(e, "p")[0, 0], 0)
        self.assertIn("com", e["d"].data[0])
        self.assertEqual(e["l"], "en")
        self.assertEqual(e["g"], "de")

    def test_bleu_rouge_documented(self):
        e = env(
            'r=rougeEvaluationScore(tokenizedDocument('
            '"the fast brown fox jumped over the lazy '
            'dog"),tokenizedDocument(['
            '"the quick brown animal jumped over the lazy '
            'dog";"the quick brown fox jumped over the '
            'lazy dog"]));'
            'c=tokenizedDocument("a simple summary '
            'document containing some words");'
            'f=tokenizedDocument(["a simple document";'
            '"another document with some words"]);'
            "r1=rougeEvaluationScore(c,f);"
            "r2=rougeEvaluationScore(c,f,'NgramLength',2);"
            'b=bleuEvaluationScore(tokenizedDocument('
            '"the cat sat down"),tokenizedDocument('
            '"the cat sat down"));'
            'b0=bleuEvaluationScore(tokenizedDocument('
            '"the cat"),tokenizedDocument("the cat"));')
        self.assertAlmostEqual(arr(e, "r")[0, 0], 8 / 9,
                               places=12)
        self.assertAlmostEqual(arr(e, "r1")[0, 0], 1.0,
                               places=12)
        self.assertAlmostEqual(arr(e, "r2")[0, 0], 0.5,
                               places=12)
        self.assertAlmostEqual(arr(e, "b")[0, 0], 1.0,
                               places=12)
        # documented: fewer than four tokens scores zero
        self.assertEqual(arr(e, "b0")[0, 0], 0.0)

    def test_rake_textrank_summary(self):
        e = env(
            't=rakeKeywords(tokenizedDocument('
            '"red fox jumps over lazy dog"),'
            "'MaxNumKeywords',1);o=t.Score;"
            's=textrankScores(tokenizedDocument('
            '["cat dog";"cat fish";"zebra"]));'
            "p=sum(s);"
            'u=extractSummary(tokenizedDocument('
            '["cats sleep";"dogs bark";"cats and dogs"]),'
            "'MaxNumSentences',2);n=numel(u);")
        self.assertGreater(arr(e, "o")[0, 0], 0)
        self.assertAlmostEqual(arr(e, "p")[0, 0], 1.0,
                               places=9)
        self.assertEqual(arr(e, "n")[0, 0], 2)

    def test_lda_lsa_topkwords(self):
        e = env(
            'b=bagOfWords(tokenizedDocument(['
            '"cat dog cat";"fish bird fish";'
            '"cat kitten cat";"bird fish bird"]));'
            "m=fitlda(b,2,'Verbose',0);"
            "o=sum(m.TopicWordProbabilities,1);"
            "d=sum(m.DocumentTopicProbabilities,2);"
            "t=topkwords(m,2,1);w=t.Word;"
            "l=fitlsa(b,2);c=l.ComponentWeights;")
        np.testing.assert_allclose(arr(e, "o"), [[1, 1]],
                                   atol=1e-9)
        np.testing.assert_allclose(
            arr(e, "d"), [[1], [1], [1], [1]], atol=1e-9)
        self.assertEqual(len(e["w"].data), 2)
        self.assertTrue(np.all(arr(e, "c") > 0))

    def test_embedding_train_read(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "emb.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("2 3\ncat 1 0 0\ndog 0 1 0\n")
            e = env(
                "e=trainWordEmbedding(tokenizedDocument("
                '["cat dog cat";"dog fish dog"]),'
                "'Dimension',2,'MinCount',1);"
                "o=e.Dimension;v=e.Vocabulary;"
                f"r=readWordEmbedding('{path}');"
                "p=r.Dimension;w=r.Vocabulary;")
        self.assertEqual(arr(e, "o")[0, 0], 2)
        self.assertEqual(e["v"].data[0],
                         ["cat", "dog", "fish"])
        self.assertEqual(arr(e, "p")[0, 0], 3)
        self.assertEqual(e["w"].data[0], ["cat", "dog"])

    def test_files_html_cloud_scatter(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "notes.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("hello text analytics")
            e = env(
                f"s=extractFileText('{path}');"
                "h=htmlTree('<html><body><p>hi</p>"
                "</body></html>');t=h.Tag;"
                "c=wordcloud(bagOfWords(tokenizedDocument("
                "'cat dog cat')));o=c.Count;"
                "p=textscatter(tokenizedDocument("
                '["cat dog";"cat fish"]));x=p.X;'
                "w=wordCloudCounts(bagOfWords("
                "tokenizedDocument('cat dog cat')));"
                "q=w.Count;"
                "d=replaceNgrams(tokenizedDocument("
                "'new york city'),[\"new\" \"york\"],\"nyc\");"
                "j=joinWords(d);a=j(1);"
                "r=editDistanceSearcher([\"cat\" \"dog\"]);"
                "n=r.NumWords;")
        self.assertEqual(e["s"], "hello text analytics")
        self.assertEqual(e["t"], "html")
        np.testing.assert_allclose(arr(e, "o"), [[2], [1]])
        self.assertEqual(arr(e, "x").shape, (3, 1))
        np.testing.assert_allclose(arr(e, "q"), [[2], [1]])
        self.assertEqual(e["a"].data[0][0], "nyc city")
        self.assertEqual(arr(e, "n")[0, 0], 2)


class TestD3D4D5D6(unittest.TestCase):
    def test_bare_names(self):
        e = env("d=tokenizedDocument;o=d.NumDocuments;"
                "w=stopWords;n=numel(w);"
                "b=bagOfWords;m=b.NumWords;"
                "t=abbreviations;")
        self.assertEqual(arr(e, "o")[0, 0], 1)
        self.assertGreater(arr(e, "n")[0, 0], 50)
        self.assertEqual(arr(e, "m")[0, 0], 0)

    def test_lemma_documented(self):
        e = env(
            'd=normalizeWords(tokenizedDocument(['
            '"I am building a house.";'
            '"The building has two floors."]),'
            "'Style','lemma');s=joinWords(d);"
            "a=s(1);b=s(2);"
            "p=addPartOfSpeechDetails(tokenizedDocument(["
            '"I am building a house.";'
            '"The building has two floors."]));'
            "q=normalizeWords(p,'Style','lemma');"
            "t=joinWords(q);c=t(2);"
            "o=normalizeWords('running','Style','lemma');")
        self.assertEqual(e["a"].data[0][0],
                         "i be build a house .")
        self.assertEqual(e["b"].data[0][0],
                         "the build have two floor .")
        self.assertEqual(e["c"].data[0][0],
                         "the building have two floor .")
        self.assertEqual(e["o"], "run")

    def test_token_details_columns(self):
        e = env(
            'td=tokenDetails(tokenizedDocument("the cat"));'
            "o=td.LineNumber;"
            "d=addPartOfSpeechDetails(tokenizedDocument("
            '"The cat sat. Dogs run."));'
            "u=tokenDetails(d);p=u.PartOfSpeech;"
            "n=u.SentenceNumber;"
            "l=addLemmaDetails(tokenizedDocument("
            '"the floors"));v=tokenDetails(l);'
            "m=v.Lemma;")
        np.testing.assert_allclose(arr(e, "o"), [[1], [1]])
        self.assertEqual(e["p"].data[0][0], "determiner")
        np.testing.assert_allclose(
            arr(e, "n"), [[1], [1], [1], [1], [2], [2], [2]])
        self.assertEqual(e["m"].data[1][0], "floor")

    def test_split_sentences_abbreviations(self):
        e = env(
            'a=splitSentences("Dr. Smith came. He left.");'
            "o=numel(a);"
            'b=splitSentences("Book an appt. today.");'
            "p=numel(b);"
            'c=splitSentences("Book an appt. We meet.");'
            "q=numel(c);"
            'd=splitSentences("See fig. 3.");r=numel(d);'
            'f=splitSentences("The height is 30 in. '
            'The width is 10 in.");s=numel(f);'
            'g=splitSentences("Come in. Sit down.");'
            "t=numel(g);")
        self.assertEqual(
            [arr(e, k)[0, 0] for k in "op qrst".replace(" ","")],
            [2, 1, 2, 1, 2, 2])

    def test_sparse_outputs(self):
        e = env(
            "o=issparse(cosineSimilarity("
            'tokenizedDocument(["cat dog";"cat"])));'
            "p=issparse(bm25Similarity("
            "tokenizedDocument('cat dog')));"
            "q=full(cosineSimilarity(tokenizedDocument("
            '["cat dog";"cat fish"])));')
        self.assertTrue(bool(arr(e, "o")[0, 0]))
        self.assertTrue(bool(arr(e, "p")[0, 0]))
        np.testing.assert_allclose(
            arr(e, "q"), [[1, 0], [0, 1]], atol=1e-12)

    def test_invalid_raises_evalerror(self):
        for src in (
                "o=context(tokenizedDocument('a b'),42);",
                "o=bleuEvaluationScore(tokenizedDocument("
                "'a b c d'),tokenizedDocument('a b'),"
                "'NgramWeights',[0.5 0.6]);",
                "o=rougeEvaluationScore(tokenizedDocument("
                "'a b'),tokenizedDocument('a b'),"
                "'ROUGEMethod','skip-bigrams');",
                "o=fitlda(bagOfWords(tokenizedDocument("
                "'a b')),2,'Solver','savb');",
                "o=normalizeWords('running','Language','ja');",
                "o=extractFileText('no-such-file-461.txt');",
                "o=readWordEmbedding('no-such-461.txt');"):
            with self.assertRaises(mr.EvalError) as cm:
                mr.run_source(src)
            self.assertNotIn("تعریف‌نشده", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
