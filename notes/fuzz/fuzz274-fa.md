# گام ۲۷۴، لاین ۲ — فازینگ دیفرانسیلی خانوادهٔ توزیع‌های آماری

شاهد: `fuzz274_scratch.py`، سه بذر 274274 و 2718 و 42، هر بذر ۴٬۲۶۱ کیس
(جمع ۱۲٬۷۸۳) در برابر `scipy.stats` و قرارداد مستند MathWorks. خانواده:
pdf/cdf/inv برای norm و logn و exp و gam و beta و chi2 و t و f و ev و wbl و
rayl و unif و gev و gp و nct و ncx2 و ncf و bino و poiss و geo و nbin و
hyge و unid (هر بخش ۶۰ عنصر در هر بذر)، به‌علاوهٔ ۲۷ پروب پارامتر نامعتبر
و ۳۴ پروب نام غایب در هر بذر. تلرانس نسبی 1e-8.

## شمارش پیش و پس (هر بذر)

| | پیش از `ext_fuzz274` | پس از آن |
|---|---|---|
| جمع | ۱۸۱ / ۴٬۲۶۱ | ۱۴۷ / ۴٬۲۶۱ |
| gevpdf با ترتیب MathWorks | ۶۰ | ۶۰ (D1) |
| gevcdf با ترتیب MathWorks | ۶۰ | ۶۰ (D1) |
| پارامتر نامعتبر ← NaN | ۲۷ | ۲۷ (D2) |
| نام‌های غایب | ۳۴ | ۰ (D3، بسته شد) |

هر سه بذر عیناً همین شمارش را دادند (جمع سه بذر: ۵۴۳ ← ۴۴۱ از ۱۲٬۷۸۳).
همهٔ بخش‌های pdf/cdf/inv ثبت‌شده جز D1 دقیق‌اند: ۰ ناهمخوانی در ۶۷ بخش،
از جمله `gevinv` با ترتیب مستند خودش `(p,k,mu,sigma)` و `normcdf(...,'upper')`.

## کلاس‌های نقص

### D1 — ترتیب پارامتر GEV در gevpdf/gevcdf/gevrnd (کاتالوگ، اصلاح با هماهنگ‌کننده)

MathWorks: `gevpdf(x,k,sigma,mu)` و `gevcdf(x,k,sigma,mu,'upper')`.
تراز `(x,k,mu,sigma)` می‌خواند. بازتولید کمینه: `gevpdf(0,0,1,0)` باید
`exp(-1)=0.3679` بدهد، خطای «sigma باید مثبت باشد» می‌دهد؛ و
`gevpdf(1,0.2,2,5)` بی‌صدا مقیاس و مکان را جابه‌جا می‌کند. نکتهٔ قرارداد:
`gevinv(p,k,mu,sigma)` در MathWorks واقعاً ترتیب دیگری دارد و تراز در آن
درست است؛ اصلاح D1 نباید gevinv را دست بزند. ترتیب `parmhat` در `gevfit`
هم باید با همین اصلاح وارسی شود. ماژول ext_fuzz نمی‌تواند نام موجود را
override کند، پس D1 در نگهبان `expectedFailure` است.

### D2 — پارامتر نامعتبر خطا می‌دهد، نه NaN (کاتالوگ، اصلاح با هماهنگ‌کننده)

قرارداد MathWorks در توابع توزیع: پارامتر بیرون بازه `NaN` می‌دهد
(عنصر‌به‌عنصر؛ عنصرهای معتبر همان فراخوانی حساب می‌شوند). هر ۲۷ پروب
تراز خطای EvalError داد، از جمله `normpdf(0,0,-1)` و `norminv(1.1)` و
`betapdf(0.5,-1,2)` و `binopdf(1,10,1.5)` و `poisspdf(1,-1)` و
`unifpdf(0.5,1,0)` و `hygepdf(1,10,20,3)` و `geopdf(1,0)`. خانواده‌های
درگیر: norm و beta و gam و exp و chi2 و t و bino و poiss و unif و wbl و
rayl و geo و hyge و logn و ev و f و nbin و unid. در نگهبان
`expectedFailure` است. نام‌های تازهٔ D3 از همین حالا قرارداد NaN را
رعایت می‌کنند.

### D3 — ۳۴ نام مستند غایب بود؛ در `ext_fuzz274.py` ساخته شد

- خانوادهٔ `*stat` (میانگین و واریانس، ۲۳ نام): betastat و chi2stat و
  evstat و expstat و fstat و gamstat و geostat و gevstat و gpstat و
  hygestat و lognstat و nbinstat و ncfstat و nctstat و ncx2stat و
  normstat و poisstat و raylstat و tstat و unidstat و unifstat و
  weibstat و wblstat. پیش از آن فقط binostat بود. قرارداد: پارامتر
  نامعتبر NaN عنصر‌به‌عنصر، گشتاور تعریف‌نشده NaN (مثال مستند
  `fstat(1:5,1:5)` و `tstat` عیناً نشست)، `gevstat(k,sigma,mu)` با
  ترتیب MathWorks.
- خانوادهٔ `*like` (منفی لگاریتم درست‌نمایی و avar، ۱۰ نام): betalike و
  evlike و explike و gamlike و gevlike و lognlike و nbinlike و normlike
  و wbllike و weiblike، با censoring و freq اختیاری و nll نامتناهی برای
  دادهٔ بیرون تکیه‌گاه. avar وارون اطلاعات فیشر است: تحلیلی برای هشت
  نام، و برای gevlike و nbinlike با کوادراتور شبکهٔ چندکی (خطای آن در
  نگهبان فقط با مثبت‌معین بودن سنجیده شده، نه مقدار دقیق — ماندهٔ صادقانه).
- `trnd(nu[, m, n | [m n]])` از جریان rng مفسر؛ با `rng(seed)`
  بازتولیدپذیر.

## نگهبان

`test_fuzz274.py`: ۶ تست (۴ سبز، ۲ expectedFailure برای D1 و D2).
مقادیر stat در برابر `scipy.stats` moments و nll در برابر logpdf/logpmf
سنجیده شده‌اند؛ مثال‌های مستند fstat و tstat عیناً پین شده‌اند.
