# گام ۴۵۸ — فازینگ هستهٔ Text Analytics Toolbox (Lane 2)

## شاهد و روش

خانوادهٔ برگزیده Text Analytics Toolbox است؛ خانواده‌ای نو
برای خانه، بیرون از خانواده‌های پیشین (audio و
bioinformatics و curve-fitting و financial و sysid و
robotics و RF و mapping و aero و comm و wavelet و fuzzy و
sparse-solver و colour و RNG و cell/struct). پیش از ساخت،
هر ۳۲ نام زیر در `mr.BUILTINS` غایب بودند (`exist` برابر
0؛ شمار builtinها در آغاز ۳٬۴۸۹ بود).

شاهد `fuzz_458.py` است با سه بذر 458458 و 2718 و 42:
۲۲۵ کیس و ۱۳٬۵۱۴ عنصر. مرجع‌ها مستقل در خود فازر پیاده
شده‌اند و هیچ‌یک پیاده‌سازی تراز را صدا نمی‌زنند؛ سوی تراز
فقط از `mr.run_source` رانده می‌شود و خروجی‌های متن و جدول
به عدد کدگذاری می‌شوند (`double(...)` چسباندهٔ توکن‌ها و
ماتریس شمارش و ستون‌های جدول) تا هر عنصر یک اسکالر
مقایسه‌شده باشد. مرجع‌ها: توکن‌سازی با الگوهای پیچیدهٔ
مستند (هشتگ و منشن و نشانی وب و ایمیل و ایموجی متنی)،
شمارش کیسهٔ واژه و n-gram با واژگان به ترتیب نخستین‌دید،
tf-idf با IDF مستند `normal` یعنی `log(N/NT)` (مثال عددی
سونت‌های مستند: 154 سند و واژهٔ در 4 سند برابر
`log(154/4)=3.6507`)، شباهت کسینوسی بر همان tf-idf،
BM25 و BM25+ با هر هفت فرمول IDFWeight مستند، جفت‌های
مثال منتشرشدهٔ الگوریتم Porter (1980) برای
`normalizeWords`، و برنامه‌ریزی پویای Levenshtein برای
`editDistance`. ورودی نامعتبر فقط وقتی گذر می‌کند که
`EvalError` بی‌نشانهٔ «تعریف‌نشده» برخیزد؛ خطای نام غایب
ورودی نامعتبر شمرده نمی‌شود.

| بخش | کیس | عنصر | ناهمخوان پیش | ناهمخوان پس |
|---|---:|---:|---:|---:|
| bag | 27 | 1,887 | 1,887 | 0 |
| edit_html | 18 | 165 | 165 | 0 |
| invalid | 60 | 60 | 60 | 0 |
| ngrams | 27 | 5,092 | 5,092 | 0 |
| preprocess | 39 | 3,191 | 3,191 | 0 |
| similarity | 21 | 459 | 459 | 0 |
| tokenize | 33 | 2,660 | 2,660 | 0 |
| **جمع** | **225** | **13,514** | **13,514** | **0** |

مثال‌های مستند در شاهد نشسته‌اند: توکن‌سازی
`Learn how to analyze text in #MATLAB! :-D see
https://www.mathworks.com/help/` با 11 توکن و صورت
`DetectPatterns` فقط هشتگ با 24 توکن، `removeStopWords`
روی دو جملهٔ مستند با خروجی `example short sentence` و
`second short sentence`، و `CustomTokens` با `C++` و
`C#`. عدد پیشین با برداشتن موقت `ext_fuzz458.py` و
بازاجرای همان فازر دوباره گرفته شد و همان ۱۳٬۵۱۴ از
۱۳٬۵۱۴ ماند.

نگهبان `test_fuzz458.py`: ‏16 تست، 10 گذر و 6 شکست
موردانتظار (D1 تا D6). نمایهٔ DOCS هم‌گام شد و توابع از
۳٬۴۸۹ به ۳٬۵۲۱ رسید (+۳۲).

## نام ردشده

`bagOfWord` و `tokenizeDocument` و `wordFrequency` تابع
مستند Text Analytics نیستند و ساخته نشدند؛ `exist` هر سه
0 ماند و در نگهبان پین شد. صورت مستند `bagOfWords` و
`tokenizedDocument` و `topkwords` است.

## نام‌های ساخته‌شده (۳۲)

همه فقط در `ext_fuzz458.py`، با راهنمای فارسی و
اعتبارسنجی سخت‌گیرانهٔ `EvalError`:

- سند و مدل: `tokenizedDocument` و `bagOfWords` و
  `bagOfNgrams` و `addDocument` و `removeDocument` و
  `removeInfrequentWords` و `removeInfrequentNgrams` و
  `removeNgrams` و `removeEmptyDocuments`
- پیش‌پردازش: `removeWords` و `removeShortWords` و
  `removeLongWords` و `removeStopWords` و `stopWords` و
  `normalizeWords` و `erasePunctuation` و `eraseTags` و
  `eraseURLs` و `decodeHTMLEntities` و `replaceWords` و
  `splitSentences`
- شمارش و شباهت: `topkwords` و `topkngrams` و
  `cosineSimilarity` و `bm25Similarity` و `editDistance`
- دسترسی سند: `joinWords` و `doc2cell` و `doclength` و
  `containsWords` و `containsNgrams` و `tokenDetails`

`tokenizedDocument` گزینه‌های `TokenizeMethod`
(`unicode` و `none`) و `DetectPatterns` و `CustomTokens`
و `RegularExpressions` و `Language` را دارد؛
`bagOfNgrams` پیش‌فرض `NgramLengths` برابر 2 و صورت
`(uniqueNgrams,counts)` را دارد؛ `cosineSimilarity` هر
چهار صورت مستند (سند، سند و پرس‌وجو، مدل و پرس‌وجو،
ماتریس عددی) و `bm25Similarity` گزینه‌های مستند
`IDFWeight` و `TFScaling` و `DocumentLengthScaling` و
`IDFCorrection` و `DocumentLengthCorrection` را دارد.

## کاتالوگ نقص‌ها

- **D1 — سند و مدل ساختارند نه کلاس.** `class` روی سند
  `struct` می‌گوید و دیسپچ نام‌های موجود روی آن‌ها نیست:
  `tfidf(bag)` و `encode(bag,documents)` و
  `lower(documents)` و `upper` و `string(document)` و
  `join(bag1,bag2)` خطای نام موجود می‌دهند، چون این لاین
  حق بازنویسی نام موجود ندارد. در نگهبان پین شد.
- **D2 — همسایه‌های مستند هنوز غایب‌اند.** `context` و
  `docfun` و `correctSpelling` و `addSentenceDetails` و
  `addTypeDetails` و `addPartOfSpeechDetails` و
  `addEntityDetails` و `addLemmaDetails` و
  `addDependencyDetails` و `addLanguageDetails` و
  `abbreviations` و `topLevelDomains` و `corpusLanguage`
  و `bleuEvaluationScore` و `rougeEvaluationScore` و
  `rakeKeywords` و `extractSummary` و `textrankScores` و
  `ldaModel` و `fitlda` و `fitlsa` و
  `trainWordEmbedding` و `readWordEmbedding` و
  `fastTextWordEmbedding` و `wordEmbedding` و
  `extractFileText` و `htmlTree` و `wordcloud` و
  `textscatter` و `editDistanceSearcher` و
  `replaceNgrams` و `wordCloudCounts` ساخته نشدند و برای
  گام سازگاری بعد ماندند؛ بردار `exist` آن‌ها در نگهبان
  پین شد.
- **D3 — نام برهنهٔ سازنده‌ها.** صورت مستند
  `documents = tokenizedDocument` و `words = stopWords`
  بی پرانتز در خانه متغیر تعریف‌نشده خوانده می‌شود؛ صورت
  پرانتزی کار می‌کند. در نگهبان پین شد.
- **D4 — lemma و زبان‌های دیگر و mecab نیست.**
  `normalizeWords` با `Style` برابر `lemma` و
  `Language` جز `en` (ژاپنی و آلمانی و کره‌ای) و
  `TokenizeMethod` برابر `mecab` خطای نام‌دار می‌دهند و
  عدد و متن ساخته نمی‌شود. در نگهبان پین شد.
- **D5 — ستون‌های بیشتر tokenDetails و اختصار جمله.**
  جدول فقط `Token` و `DocumentNumber` و `Type` و
  `Language` دارد و ستون مستند `LineNumber` و جز آن
  نیست؛ `splitSentences` قاعدهٔ سادهٔ نشانهٔ پایان است و
  اختصار (`Dr.`) را نمی‌شناسد. در نگهبان پین شد.
- **D6 — خروجی کامل است نه sparse.** `Counts` مدل و
  خروجی `cosineSimilarity` و `bm25Similarity` مستند
  sparse‌اند؛ خانه ماتریس کامل برمی‌گرداند و `issparse`
  آن‌ها false است. در نگهبان پین شد.

## قراردادهای پین‌شده و مانده‌های صادقانه

MATLAB زنده وارسی نشده است؛ این‌ها قرارداد پین‌شده‌اند و
در راهنمای هر تابع نیز نشسته‌اند:

- سند میدان‌های `Vocabulary` و `NumDocuments` و
  `Documents` دارد (میدان مستند فقط `Vocabulary` است)؛
  مدل واژه `NumWords` و `Counts` و `Vocabulary` و
  `NumDocuments` و مدل n-gram میدان‌های `Counts` و
  `Vocabulary` و `Ngrams` و `NgramLengths` و `NumNgrams`
  و `NumDocuments` دارد.
- واژگان و n-gramها به ترتیب نخستین‌دیدند (مثال سونت
  مستند همین را نشان می‌دهد)؛ ترتیب n-gram سند-محور و
  طول-محور درون هر سند است و گره `topkwords` و
  `topkngrams` با ترتیب نخستین‌دید شکسته می‌شود.
- توکن‌ساز ساده‌سازی Unicode Annex #29 است: واژه با
  آپاستروف درونی، عدد با بخش اعشاری، نشانهٔ تک‌نویسه‌ای؛
  الگوهای پیچیده با بلندترین تطابق برگزیده می‌شوند و
  `TopLevelDomains` پذیرفته و بی‌اثر است.
- فهرست `stopWords` فهرست انگلیسی خانه است (برابر
  فهرست رایج ۱۷۹واژه‌ای) و همانی بیت‌به‌بیت و شکل دقیق
  آن با MathWorks وارسی نشده است؛ شاهد فقط مثال مستند
  `removeStopWords` و عضویت واژه‌های هسته است.
  `removeStopWords` پیش‌فرض `IgnoreCase` برابر true
  پین شده است.
- پیش‌فرض‌های BM25 برابر `TFScaling` ‏1.2 و
  `DocumentLengthScaling` ‏0.75 و `IDFCorrection` ‏0.25
  پین شده‌اند (صفحهٔ مستند مقدار پیش‌فرض را در متن
  خوانده‌شده نداد) و هر رخداد واژهٔ پرس‌وجو جداگانه
  شمرده می‌شود؛ `avgIDF` در `textrank` میانگین IDF
  کلاسیک روی همهٔ واژگان است.
- `cosineSimilarity` پیش‌فرض `TFWeight` برابر `raw` و
  `IDFWeight` برابر `normal` پین شده (با مثال عددی سونت
  سازگار است) و سطر صفر شباهت صفر می‌دهد.
- `normalizeWords` توکن حرفی را کوچک و ریشه‌یابی Porter
  می‌کند و نشانه‌گذاری را دست‌نخورده می‌گذارد؛
  `erasePunctuation` روی متن نویسهٔ نشانه را حذف می‌کند
  بی جایگزین فاصله و روی سند توکن بی‌حرف‌عدد را
  می‌اندازد؛ `eraseURLs` فاصلهٔ دوتایی به جا می‌گذارد.
- `containsWords` و `containsNgrams` ماتریس منطقی سند در
  واژه/n-gram برمی‌گردانند و `joinWords` جداکنندهٔ
  اختیاری دوم می‌گیرد؛ هر دو با MATLAB زنده وارسی
  نشده‌اند.
- `removeShortWords` و `removeLongWords` طول را واجب
  می‌گیرند (مثال‌های مستند همیشه می‌دهند) و مرزها
  «حداکثر length» و «دست‌کم length» است.

## منابع قرارداد

صفحه‌های MathWorks Text Analytics Toolbox (خوانده‌شده در
2026-12-25): Text Data Preparation و Modeling and
Prediction و صفحه‌های `tokenizedDocument` و `tfidf` و
`bagOfNgrams` و `cosineSimilarity` و `bm25Similarity` و
`tokenDetails` و `topkngrams` و `removeInfrequentNgrams`.
الگوریتم ریشه‌یابی از Porter (1980) با جفت‌های مثال
منتشرشدهٔ خودش و فرمول‌های IDF از همان صفحه‌های مستند
آمده‌اند؛ مثال‌های مستند 11 و 24 توکن و
`removeStopWords` آن‌ها را در شاهد بستند.
