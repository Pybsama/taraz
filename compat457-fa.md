# گام ۴۵۷ — بستن نقص‌های D1 تا D5 فاز بیوانفورماتیک (Lane 1)

منبع نقص‌ها: `fuzz454-fa.md`. شاهد هر حکم: مثال‌های مستند
MathWorks، جدول‌های استاندارد NCBI، و محاسبهٔ مستقل در
`test_compat457.py` و `test_fuzz454.py`. عددها از اجرای
واقعی‌اند، نه از شمارش نام.

## حکم هر نقص

- **D1 — ماندهٔ صادقانه.** هم‌ترازی مستند آرایهٔ نویسه‌ای
  3 در N است؛ خانه نوع ماتریس نویسه‌ای چندسطر ندارد و
  `char()` خانه آگاهانه سلول ستونی برمی‌گرداند تا هر متن
  دقیق بماند. ساختن نوع تازه معماری هسته است و دسترسی
  `al{1}` را می‌شکند؛ پس خروجی سلول 3 در 1 از سه سطر
  می‌ماند و تست D1 در `test_fuzz454.py` همچنان
  expectedFailure است.
- **D2 — بسته.** هر ۲۲ همسایهٔ مستند ساخته شد:
  oligoprop و ntdensity و blosum و dayhoff و gonnet و
  nuc44 و pam و localalign و seqconsensus و seqprofile و
  palindromes و restrict و cleave و cleavelookup و
  randseq و seq2regexp و seqmatch و seqshoworfs و
  proteinplot و isotopicdist و seqlogo و seqdisp.
  پروب exist هر ۲۲ از 0 به 5 رسید.
- **D3 — بسته.** نام‌های بی‌پرانتز aminolookup و
  baselookup و geneticcode (و gonnet و dayhoff و nuc44)
  به فهرست فراخوان بی‌ورودی `mr.py` افزوده شد؛ پیش از
  آن خطای «متغیر تعریف‌نشده» بود، اکنون جدول کامل
  برمی‌گردد.
- **D4 — بسته با ماندهٔ سطح‌ها.** ماتریس نام‌دار
  BLOSUM62 (مقیاس 0.5) و PAM250 و DAYHOFF (1/3) و
  GONNET (log2(10)/10) به هم‌ترازی افزوده شد و توابع
  blosum و pam و dayhoff و gonnet و nuc44 با MatrixInfo
  و گزینه‌های Order و Extended ساخته شد. مثال مستند
  swalign با pam250 و GapOpen 5 امتیاز دقیق 8 داد
  (خام 24 در 1/3). سطح‌های دیگر مستند (BLOSUM30 تا
  100 جز 50 و 62، PAM10 تا 500 جز 250) با خطای
  نام‌دار می‌مانند؛ راه جایگزین ماتریس عددی است.
- **D5 — بسته.** گزینهٔ PKVals فایل قالب Emboss.pK
  (سطرهای «نام مقدار»: N_term و K و R و H و D و E و C
  و Y و C_term) را می‌خواند؛ نام `Emboss.pK` جدول
  پیش‌فرض مستند است و فایل نایافت خطای نام‌دار است،
  چنان‌که در متلب. pI فایل سفارشی با ریشهٔ مستقل
  Henderson-Hasselbalch تا 6 رقم دهدهی نشست.

## شاهدهای عددی

- oligoprop مثال مستند نخست: GC برابر 36، MolWeight
  برابر 7582.01، Tm پایه 52.764 و نمکی 60.8629، سطر
  SantaLucia 1998 ترمو [-190.2, -522.9, -34.2974] و
  دایمر `tAGCTtcatcgttgacttctactaa` عیناً.
- oligoprop مثال دوم: GC برابر 53.5714، GCdelta برابر
  3.5714، MolWeight برابر 4332.885، دلتا 20.015،
  سنجاق‌سر `ACGTagaggACGTn` و 3 سطر دایمر مستند.
- seq2regexp هر دو مثال مستند عیناً:
  `AC[ATW]T[ACM]A[ACGTRYKMSWBDHVN]` و با
  ambiguous نادرست `AC[AT]T[AC]A[ACGT]`.
- BLOSUM62: A-A برابر 4 و W-W برابر 11 و I-V برابر 3؛
  PAM250: W-W برابر 17 و C-C برابر 12؛ GONNET بیشینه
  14.2 و کمینه ‎-8؛ NUC44 قطری 5 و ناتطابق ‎-4.
- isotopicdist آلانین: جرم مونوایزوتوپی 89.047679 و
  میانگین 89.09408.

## قراردادهای پین‌شده و مانده‌ها

- Hairpins و Dimers در oligoprop سلول سطرهای متنی‌اند،
  نه آرایهٔ نویسه‌ای (همان قید D1). سه مجموعهٔ
  نزدیک‌ترین‌همسایه جز SantaLucia 1998 با همان
  پارامترها تقریب خورده‌اند و Tmهای نزدیک‌ترین‌همسایه
  فرمول دقیق متلب را ندارند؛ Tm پایه و نمکی و ترموی
  SantaLucia 1998 دقیق‌اند.
- پایگاه REBASE در restrict و پایگاه پروتئاز در cleave
  زیرمجموعهٔ آنزیم‌های رایج است (33 محدودکننده و 14
  پروتئاز)؛ الگوی دلخواه با Position راه کامل است.
  برش ASP-N در جای درست زیستی (آغاز D) است، برخلاف
  عدد مستند cleavelookup که در MATLAB Answers نادرست
  گزارش شده است.
- توابع نمایشی (seqlogo و proteinplot و seqshoworfs و
  seqdisp) مقدار برمی‌گردانند و پنجره نمی‌گشایند؛ شکل
  خروجی palindromes و localalign و ntdensity پین‌شده
  است و پیش‌فرض Window در ntdensity و MinimumLength
  در seqshoworfs حدس پین‌شده‌اند، نه مستند وارسی‌شده.
- Entropy و ExpectedScore در MatrixInfo از تعریف
  لگاریتم بخت با بسآمد پس‌زمینهٔ استاندارد حساب
  می‌شوند، نه رونویسی از جدول متلب.

## عددها

- builtinها: آغاز گام 3489، سهم این لاین ‎+22 نام تازه
  (بازتعریف صفر)؛ شمار هم‌زمان با لاین‌های موازی در
  لحظهٔ سنجش 3543 بود.
- گارد: `test_fuzz454` سیزده قبولی و یک expectedFailure
  (D1) از 14؛ `test_compat457` نه از 9؛ رگرسیون
  `test_compat453` سیزده از 13.
