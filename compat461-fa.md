# گام ۴۶۱ — بستن نقص‌های D1 تا D6 تحلیل متن (Lane 1)

منبع نقص‌ها: `fuzz458-fa.md`. شاهد هر حکم: صفحه‌های رسمی
MathWorks (خوانده‌شده ۲۰۲۶-۱۲-۲۵: `tfidf` و `bagOfWords` و
`tokenDetails` و `addSentenceDetails` و
`addPartOfSpeechDetails` و `addTypeDetails` و
`addLanguageDetails` و `normalizeWords` و `abbreviations`
و `context` و `correctSpelling` و `rougeEvaluationScore`
و `rakeKeywords` و `textrankScores` و `ldaModel` و
`fitlda` و `wordEmbedding` و `trainWordEmbedding` و
`readWordEmbedding` و `extractFileText`) و مثال‌های عددی
مستند آن‌ها در `test_compat461.py`. عددها از اجرای
واقعی‌اند.

## حکم هر نقص

- **D1 — دیسپچ بسته، ماندهٔ class.** `tfidf(bag)` و
  `tfidf(bag,documents)` با گزینه‌های مستند `TFWeight` و
  `IDFWeight` و `IDFCorrection` و `Normalized` و
  `DocumentsIn` و خروجی sparse، `encode(bag,documents)`
  sparse، `lower` و `upper` و `string` روی سند و
  `join(bag1,bag2)` برای هر دو مدل ساخته شد؛ ورودی
  غیرسندی به تابع اصلی خانه می‌رسد (encode مخابراتی و
  lower رشته‌ای دست‌نخورده). مانده: `class` سند و مدل
  همچنان `struct` می‌گوید.
- **D2 — ۳۰ از ۳۲ بسته.** ساخته شد: context و docfun و
  correctSpelling و addSentenceDetails و addTypeDetails
  و addPartOfSpeechDetails و addEntityDetails و
  addLemmaDetails و addLanguageDetails و abbreviations و
  topLevelDomains و corpusLanguage و bleuEvaluationScore
  و rougeEvaluationScore و rakeKeywords و extractSummary
  و textrankScores و ldaModel و fitlda و fitlsa و
  trainWordEmbedding و readWordEmbedding و wordEmbedding
  و extractFileText و htmlTree و wordcloud و textscatter
  و editDistanceSearcher و replaceNgrams و
  wordCloudCounts. رد و پین شد: addDependencyDetails
  (بستهٔ پشتیبانی UDify می‌خواهد) و fastTextWordEmbedding
  (بستهٔ پشتیبانی fastText می‌خواهد)؛ `exist` هر دو 0
  ماند.
- **D3 — بسته.** نام برهنهٔ tokenizedDocument و stopWords
  (و bagOfWords و abbreviations مستند) به فهرست
  نام‌های برهنهٔ `mr.py` افزوده شد.
- **D4 — lemma انگلیسی بسته، ماندهٔ زبان‌ها.**
  `normalizeWords` با `Style` برابر `lemma` مثال مستند
  را عیناً می‌دهد: `I am building a house.` به
  `i be build a house .` و `The building has two
  floors.` به `the build have two floor .` و با
  addPartOfSpeechDetails واژهٔ building می‌ماند.
  `Language` جز en و `TokenizeMethod` برابر mecab
  همچنان خطای نام‌دارند.
- **D5 — بسته.** tokenDetails ستون مستند LineNumber را
  دارد و SentenceNumber و PartOfSpeech و Entity و Lemma
  با add*Details می‌آیند (ترتیب ستون‌ها مستند است).
  splitSentences جدول abbreviations را با چهار Usage
  مستند به کار می‌برد: inner در `Dr. Smith.`، regular در
  `Book an appt. today.` در برابر `Book an appt. We
  meet.`، reference در `See fig. 3.` و unit در `30 in.
  The width` در برابر `Come in. Sit down.`
- **D6 — خروجی شباهت بسته، ماندهٔ Counts.** خروجی
  cosineSimilarity و bm25Similarity و tfidf و encode
  sparse است و `issparse` آن‌ها true است. مانده:
  `Counts` مدل ماتریس کامل می‌ماند، چون میدان ساختاری
  خانه و مصرف‌کننده‌های درونی آن کامل‌اند.

## شاهدهای عددی

- tfidf: سندهای cat/dog و cat/fish ماتریس
  [[0, log 2, 0], [0, 0, log 2]] و سند تازهٔ dog با
  TFWeight دودویی log(4) داد (IDF مستند normal).
- ROUGE مثال‌های مستند عیناً: 0.8889 (8/9) و 1 و با
  NgramLength برابر 2 مقدار 0.5000. BLEU سند یکسان 1 و
  سند کوتاه‌تر از چهار توکن 0 (مستند).
- correctSpelling مثال مستند عیناً: documnent و worrds
  و cntaining اصلاح و typos ماند.
- fitlda: ستون‌های TopicWordProbabilities و سطرهای
  DocumentTopicProbabilities هر یک جمع 1؛ fitlsa روی
  دو سند ComponentWeights برابر [√3, 1].
- textrankScores جمع 1؛ wordcloud و wordCloudCounts
  شمارش [2, 1] برای cat dog cat.

## قراردادهای پین‌شده و مانده‌ها

- برچسب PartOfSpeech و Entity قاعده‌محور خانه است و با
  مدل MathWorks وارسی نشده؛ LineNumber همیشه 1 است
  (خاستگاه سطری سند نگه داشته نمی‌شود).
- فهرست abbreviations (۴۴ ردیف انگلیسی) و
  topLevelDomains (۴۶ دامنه) زیرمجموعهٔ رایج است؛
  جدول آلمانی abbreviations زیرمجموعه و ja و ko تهی
  مستند است. Usage رشته است نه categorical.
- فرهنگ correctSpelling زیرمجموعهٔ خانه است؛
  KnownWords و ExtensionDictionary راه کامل است.
- fitlda Gibbs فروریختهٔ قطعی با بذر ثابت خانه است و
  Solver جز cgs خطای نام‌دار است؛ trainWordEmbedding
  هم‌رخدادی PPMI و SVD است نه skip-gram عصبی و میدان
  Vectors افزودهٔ خانه است.
- rouge فقط روش n-grams را دارد؛ extractSummary و
  wordcloud و textscatter و htmlTree شکل خروجی
  پین‌شدهٔ خانه دارند و پنجره نمی‌گشایند؛
  extractFileText صورت PDF را ندارد و خطای نام‌دار
  می‌دهد (متن و HTML و DOCX هست).
- contextLength پیش‌فرض context برابر 5 پین شده و
  SourceText ساخته نشده است.

## عددها

- builtinها: آغاز گام ۳۵۴۳، سهم این لاین ‎+۳۰ نام تازه
  (۱۲ بازنویسی دیسپچ، دلتای صفر)؛ شمار هم‌زمان با
  لاین‌های موازی در لحظهٔ سنجش ۳۶۰۱ بود.
- نگهبان: `test_compat461` نوزده از 19؛
  `test_fuzz458` شانزده از 16 (شش تست D اکنون حکم
  بسته را می‌سنجند و expectedFailure ندارند).
- فازر گام ۴۵۸ (`fuzz_458.py`): پیش ۱۳٬۵۱۴ از ۱۳٬۵۱۴
  ناهمخوان، پس 3 از ۱۳٬۵۱۴ — هر سه همان کیس نامعتبر
  lemma در سه بذر است که با بستن D4 اکنون درست معتبر
  است؛ فایل فازر دست نخورد تا هماهنگ‌کننده آن کیس را
  به‌روز کند.
