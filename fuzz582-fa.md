# گام ۵۸۲ — ماندهٔ مستند Bioinformatics Toolbox (لاین ۲)

## شاهد و روش

هستهٔ Bioinformatics Toolbox پیش‌تر پوشش یافته بود و دوباره
ساخته نشد: در آغاز این لاین شمار builtinها ۴٬۵۸۶ بود و هر
بیست نام `nt2aa` و `aa2nt` و `basecount` و `codoncount` و
`seqprofile` و `seqconsensus` و `nwalign` و `swalign` و
`localalign` و `hmmtrain` و `hmmdecode` و `hmmviterbi` و
`restrict` و `cleave` و `randseq` و `seqmatch` و
`oligoprop` و `seqshoworfs` و `seqlogo` و `molweight` و
`isoelectric` builtin بودند و دست نخوردند؛ پس چرخش به
جعبه‌ابزار دیگر لازم نیامد، زیرا ماندهٔ مستند و غایب
بیوانفورماتیک از هجده نام بسی بیشتر بود. این گام
بیست‌وپنج نام ساخت: `seqpdist` و `seqdotplot` و
`multialign` و `profalign` و `seqinsertgaps` و
`fastaread` و `fastawrite` و `fastainfo` و `fastqread` و
`fastqwrite` و `fastqinfo` و `multialignread` و
`phytreeread` و `phytreewrite` و `phytree` و `seqlinkage`
و `seqneighjoin` و `hmmestimate` و `hmmgenerate` و `dnds`
و `pdbread` و `pdbwrite` و `ramachandran` و
`pdbtransform` و `pdbsuperpose`؛ سهم این لاین +۲۵ نام،
پیش از سهم لاین‌های موازی همان اجرا، و شمار builtinها از
۴٬۵۸۶ به ۴٬۶۱۱ رسید.

قرارداد و پیش‌فرض هر نام پیش از ساخت از صفحه‌های رسمی
MathWorks خوانده شد: `seqpdist` با روش پیش‌فرض
Jukes-Cantor و فرمول نوکلئوتید ‎-3/4 log(1-4p/3)‎ و
آمینواسید ‎-19/20 log(1-20p/19)‎ و `p-distance` و
`alignment-score` با
‎(1-score12/score11)(1-score12/score22)‎ و روش‌های
Tajima-Nei و Kimura و Tamura و Hasegawa و Nei-Tamura و
Poisson و Gamma با `a` پیش‌فرض ۲ و `Indels` از `score` و
`pairwise-del` و `complete-del` و `PairwiseAlignment` با
پیش‌فرض وابسته به برابری طول و `Squareform` و ترتیب
مثلث پایین در بردار خروجی؛ `multialign` با هم‌ترازی
پیش‌رونده و درخت راهنمای neighbor-joining و صورت
`multialign(Seqs,Tree)`؛ `profalign` با پروفایل‌های 4 یا
5 یا 20 یا 21 سطر و خروجی 5 یا 21 سطر با سطر پایانی
شکاف و `[Prof,H1,H2]` و `GapOpen` و `ExtendGap` سلولی
`{G1,G2}`؛ `seqdotplot` با
`seqdotplot(Seq1,Seq2,Window,Number)` و خروجی
`[Matches,Matrix]` تنک؛ `fastqread` با ساختار `Header` و
`Sequence` و `Quality` و `blockread` و `headeronly` و
`trimheaders`؛ `seqlinkage` با روش‌های `single` و
`complete` و `average` پیش‌فرض (UPGMA) و `weighted` و
`centroid` و `median`؛ `seqneighjoin` با روش `equivar` و
فرمول `D(n,k)` و `Reroot` پیش‌فرض midpoint؛
`phytreeread` با Newick و Nexus و `[Tree,Boot]` و
دودویی‌سازی چندشاخه با شاخهٔ صفر؛ `pdbread` با میدان
برای هر رکورد PDB و `Model.Atom` و `pdbwrite` با حفظ
شمارهٔ سریال اتم؛ و `ramachandran` با گزینه‌های `Chain`
و `Plot` و `Model`. فرمول‌های Kimura و Tamura و
Tajima-Nei و Poisson و Gamma از تعریف منتشرشدهٔ همان
روش‌ها، `dnds` از شمارش Nei-Gojobori و `pdbsuperpose` از
Kabsch است. ثبت ماژول با glob خودکار `ext_*.py` در
`mr.py` است؛ `mr.py` و `aot.py` دست نخوردند و هیچ نام
موجودی override نشد.

شاهد، فازینگ بذردار سه‌بذری (582582 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل جداگانه‌نوشته است: ۸۰۱ کیس
و ۳۴٬۸۲۴ عنصر و ناهمخوانی از ۳۴٬۸۲۴ (نبود نام) به صفر،
به‌علاوهٔ ۲۳ کیس ورودی نامعتبر قیدشکن. بخش‌ها در هر بذر:
۴۰ کیس `seqpdist` نوکلئوتیدی با پنج روش و حذف زوجی و
کامل شکاف در برابر فرمول‌های منتشرشده؛ ۲۴ کیس
آمینواسیدی Jukes-Cantor و Poisson و Gamma و
`alignment-score` با ماتریس عددی تصادفی؛ ۲۰ کیس
`seqdotplot` و `seqinsertgaps` در برابر شمارش brute؛ ۸
کیس `profalign` با بازسازی پروفایل از `H1` و `H2` و
بهینگی در برابر DP بازگشتی مستقل؛ ۱۶ کیس `multialign`
با ناورداهای طول و بازگشت توالی بی‌شکاف و بهینگی زوجی
در برابر Needleman-Wunsch بازگشتی؛ ۳۰ کیس رفت‌وبرگشت
FASTA و FASTQ و `fastainfo` و `fastqinfo` و
`multialignread` با تجزیهٔ مستقل در نگهبان؛ ۴۲ کیس
`seqlinkage` هر شش روش در برابر مرجع Lance-Williams
جداگانه‌نوشته و `seqneighjoin` هر دو روش روی درخت جمعی
با بازیابی دقیق فاصله‌های patristic و رفت‌وبرگشت Newick
و سازندهٔ `phytree`؛ ۲۴ کیس `hmmestimate` در برابر
شمارش مستقیم و `hmmgenerate` قطعی و مجازبودن گذار و
گسیل؛ ۱۰ کیس `dnds` در برابر شمارش Nei-Gojobori
جداگانه‌نوشته؛ و ۲۵ کیس خانوادهٔ PDB با خواندن و نوشتن
و `pdbtransform` چرخش تصادفی و `pdbsuperpose` با RMSD
صفر و `ramachandran` در برابر زاویهٔ دوسطحی مستقل.
دوازده نام بی‌سند رد شد و `exist` صفر می‌دهند:
`seqalign` و `globalalign` و `alignshow` و `aminocount`
و `seqmutate` و `seqpcr` و `probprofile` و `seqdist` و
`phylotree` و `newickread` و `fastq2fasta` و `pdbinfo`.
نگهبان `test_fuzz582.py` یازده تست دارد: چهار گذر و هفت
شکست مورد انتظار. مثال راهنمای هر بیست‌وپنج نام
خودبسنده اجرا شد و هر بیست‌وپنج گذشت.

## کاتالوگ انحراف‌ها

- D1: `phytree` به جای شیء MATLAB ساختار برمی‌گرداند
  (`NumLeaves` و `NumBranches` و `NumNodes` و `Pointers`
  و `Distances` و `LeafNames` و `BranchNames` و
  `Newick`) و روش‌های شیء (`get` و `prune` و `reroot` و
  جز آن) نیستند؛ ریشه‌یابی midpoint پیش‌فرض
  `seqneighjoin` نیز اعمال نمی‌شود و درخت از آخرین
  پیوند ریشه دارد. نگهبان دارد.
- D2: ماتریس امتیاز نام‌دار (`BLOSUM50` و `BLOSUM62` و
  `PAM250` و `GONNET` و `NUC44` و جز آن) خطای نام‌دار
  می‌دهد؛ ماتریس عددی یا پیش‌فرض همانی این ماژول
  (تطابق 5 و ناتطابق ‎-4‎ و `GapOpen` برابر 8) به کار
  می‌رود و پیش‌فرض مستند Gonnet و BLOSUM50 بازتولید
  نشده است. نگهبان دارد.
- D3: روش‌های `Hasegawa` و `Nei-Tamura` در `seqpdist` و
  تابع فاصلهٔ کاربر با function handle پشتیبانی
  نمی‌شوند و پیش‌فرض `Indels` یعنی `pairwise-del` با
  MATLAB سنجیده نشده است. نگهبان دارد.
- D4: `fastainfo` و `fastqinfo` زیرمجموعهٔ میدان‌های
  مستند را می‌دهند (`Filename` و `FileSize` و
  `FileModDate` و `NumEntries`)، `fastawrite` در ۶۰
  نویسه می‌شکند، `pdbwrite` به جای آرایهٔ نویسه‌ای سلول
  سطرها برمی‌گرداند و ورودی URL در خواننده‌های فایل
  پشتیبانی نمی‌شود. نگهبان دارد.
- D5: درخت راهنمای `multialign` از فاصلهٔ p پس از
  هم‌ترازی زوجی با امتیاز ساده ساخته می‌شود نه ماتریس
  Gonnet مستند و `DelayCutoff` و وزن‌دهی توالی اعمال
  نمی‌شود. نگهبان دارد.
- D6: دنبالهٔ RNG در `hmmgenerate` با MATLAB یکی نیست و
  `rng` خانه آن را بذر نمی‌کند؛ `Symbols` و `Statenames`
  سلولی برگردانده می‌شوند. نگهبان دارد.
- D7: `dnds` فقط کد ژنتیکی استاندارد را می‌پذیرد و
  شمارش Nei-Gojobori این ماژول با روش دقیق MATLAB
  سنجیده نشده است؛ اشباع `NaN` می‌دهد. نگهبان دارد.
- D8: نام میدان‌های ساختار `ramachandran` و زیرمجموعهٔ
  میدان‌های `pdbread` و جهت ماتریس `seqdotplot` و رفتار
  لبهٔ پنجرهٔ آن و گزینه‌های نمودار (`Plot` و `Regions`
  و جز آن، پذیرفته و بی‌نمایش) تعریف ثبت‌شدهٔ همین
  ماژول‌اند و با MATLAB سنجیده نشده‌اند. نگهبان ندارد.
