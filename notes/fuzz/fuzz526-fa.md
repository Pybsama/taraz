# گام ۵۲۶ — هستهٔ Deep Learning Toolbox (لاین ۲)

## شاهد و روش

خانوادهٔ برگزیده، هستهٔ حلقهٔ آموزش سفارشی Deep Learning
Toolbox، در لاین فازینگ دست نخورده بود: هیچ‌یک از
گزارش‌های fuzz406 تا fuzz522 آن را ندارد (تنها اشاره،
نام‌بردن `trainNetwork` و `layerGraph` در فهرست ماندهٔ
fuzz494 است) و دوازده نام `relu` و `leakyrelu` و `gelu`
و `sigmoid` و `softmax` و `crossentropy` و `l1loss` و
`l2loss` و `huber` و `adamupdate` و `rmspropupdate` و
`sgdmupdate` هیچ‌یک builtin نبودند. قرارداد و پیش‌فرض هر
نام پیش از ساخت از صفحه‌های رسمی MathWorks خوانده شد:
`leakyrelu` با scale پیش‌فرض 0.01؛ `gelu` با
Approximation پیش‌فرض `'none'` (فرم دقیق erf) و صورت
`'tanh'`؛ `softmax` روی بعد کانال؛ زیان‌ها با Reduction
پیش‌فرض `'sum'` و NormalizationFactor پیش‌فرض
`'batch-size'` و Mask و weights و صورت Reduction=
`'none'`؛ `huber` با TransitionPoint پیش‌فرض 1؛
`crossentropy` با ClassificationMode پیش‌فرض
`'single-label'` و صورت `'multilabel'`؛ `adamupdate` با
learnRate=0.001 و gradDecay=0.9 و sqGradDecay=0.999 و
epsilon=1e-8 و تصحیح بایاس با iteration و حالت تهی `[]`
به معنای صفر؛ `rmspropupdate` با 0.001 و sqGradDecay=0.9
و 1e-8؛ `sgdmupdate` با learnRate=0.01 و momentum=0.9.
دوازده نام ساخته شد و شمار builtin از ۴٬۰۳۷ آغاز لاین با
سهم این لاین دوازده نام افزوده شد. ثبت ماژول با glob
خودکار `ext_*.py` در `mr.py` است؛ `mr.py` دست نخورده و
فعال‌سازی نگهبان فقط `python3 -m unittest test_fuzz526`
است و نمایهٔ DOCS در الگوی گام‌های پیشین ورودی فازینگ
ندارد، پس دست نخورد.

شاهد، فازینگ بذردار سه‌بذری (526526 و 2718 و 42، در خود
نگهبان) در برابر مرجع مستقل تحلیلی است: ۱٬۹۸۰ کیس و
۱۰۴٬۵۳۰ عنصر و ناهمخوانی از ۱۰۴٬۵۳۰ (نبود نام) به صفر.
بخش‌ها در هر بذر: ۲۰۰ کشش فعال‌سازی (هر هشت صورت relu و
leakyrelu پیش‌فرض و با scale و gelu هر دو تقریب و
sigmoid و softmax هر دو جهت DataFormat) در برابر
`scipy.special` و فرم‌های بسته، با هویت جمع ستونی
softmax برابر یک؛ ۲۰۰ کشش زیان (crossentropy تک‌برچسب
وزن‌دار و ماسک‌دار با هر سه NormalizationFactor و
چندبرچسب بدون کاهش، l1loss و l2loss و huber با
TransitionPoint بذردار) در برابر کاهش حلقه‌ای جدا؛ ۲۰۰
کشش بهینه‌ساز (هر سه، با حالت تهی و حالت بذردار و
ابرپارامتر بذردار) در برابر بازگشت‌های کتابی جدا؛ ۲۰ کشش
پارامتر سلولی و struct؛ و ۴۰ کیس ورودی نامعتبر قیدشکن.
ده نام بی‌سند رد شد و `exist` صفر می‌دهند: `elu` و
`swish` و `silu` و `softplus` و `prelu` (لایه‌اند یا
مثال سفارشی، تابع عملیات مستند نیستند) و `adam` و
`rmsprop` و `sgdm` و `crossEntropy` و `huberLoss`.
نگهبان `test_fuzz526.py` یازده تست دارد: چهار گذر و هفت
شکست مورد انتظار. مثال راهنمای هر دوازده نام خودبسنده
اجرا شد.

## کاتالوگ انحراف‌ها

- D1: شیء `dlarray` ساخته نشده است؛ ورودی‌ها ماتریس
  عددی‌اند و خروجی نیز عددی است، نه dlarray قالب‌دار.
  نگهبان دارد.
- D2: مشتق‌گیری خودکار (`dlgradient` و `dlfeval`)
  سیم نشده است؛ زیان و فعال‌سازی فقط مقدار می‌دهند.
  نگهبان دارد.
- D3: ماندهٔ کاتالوگ ساخته نشده است: `dlnetwork` و
  `trainNetwork` و `layerGraph` و `trainingOptions` و
  لایه‌ها (`reluLayer` و `softmaxLayer`) و عملیات
  `fullyconnect` و `batchnorm`. نگهبان دارد.
- D4: جابه‌جایی خودکار بعدهای dlarray قالب‌دار نیست؛
  DataFormat فقط جای کانال و دسته را می‌گوید و داده
  permute نمی‌شود. نگهبان دارد.
- D5: پارامتر جدولی (table با Layer و Parameter و
  Value) در بهینه‌سازها ساخته نشده است؛ فقط عددی و
  سلولی و struct. نگهبان دارد.
- D6: بردار وزن با WeightsFormat (مانند `'UC'` برای
  وزن کانال) نگاشت نمی‌شود؛ وزن فقط اسکالر یا
  هم‌اندازه یا بردار پخش‌پذیر سطری/ستونی است. نگهبان
  دارد.
- D7: گزینهٔ TargetCategories در `crossentropy`
  ساخته نشده است. نگهبان دارد.
- D8 (بی‌نگهبان، صادقانه): سه مرز در متن استخراج‌شدهٔ
  سند روشن نیست و همان‌سان که سند می‌گوید گرفته شد:
  جای epsilon در مخرج Adam و RMSProp (بیرون ریشه،
  صورت کتابی؛ فرمول صفحهٔ رسمی تصویر است و متن ندارد)؛
  برش احتمالی لگاریتم در crossentropy برای پیش‌بینی
  صفر و یک (این‌جا برش نیست و مقدار حدی ریاضی نگه
  داشته شد)؛ و تفسیر NormalizationFactor=
  `'mask-included'` (تقسیم بر شمار ماسک هر مشاهده،
  بر پایهٔ عبارت سند؛ فازینگ سه صورت دیگر را سنجید و
  این صورت را نه). همچنین بدون DataFormat، قرارداد
  کانال‌محور CB (سطر کانال، ستون دسته) فرض این
  پیاده‌سازی است، چون ماتریس عددی قالب ندارد.
