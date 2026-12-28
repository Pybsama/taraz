# گام ۲۹۴، لاین ۲ — فازینگ خانوادهٔ چندجمله‌ای و توابع ویژه

شاهد: `fuzz294_scratch.py`، سه بذر 294294 و 2718 و 42،
در برابر NumPy و SciPy به‌عنوان مرجع مستقل، سازگارشده با
قرارداد مستند MathWorks: ضرایب از درجهٔ بالا به پایین؛
`roots` و مانده و قطب `residue` ستون و جملهٔ مستقیم `k`
سطر (خالی وقتی درجهٔ صورت کمتر است)؛ `conv` با `'same'`
بخش مرکزی هم‌اندازهٔ `u` و `'valid'` فقط جاهایی که `v`
کامل روی `u` می‌نشیند؛ `deconv` با `b = conv(a,q)+r` و
`r` هم‌اندازهٔ `b`؛ `polyfit` با `[p,S,mu]` برازش در
متغیر `(x-mu(1))/mu(2)` با `mu(2)=std(x)` و `S.df` و
`S.normr` و `S.R` با ناوردای `R'*R = V'*V` (علامت یکتا
نیست)؛ `delta` در `polyval(p,x,S)` با فرمول مستند؛ عامل
مقیاس بسل `exp(-abs(imag z))` برای J و Y و
`exp(-abs(real z))` برای I و `exp(z)` برای K و
`exp(-+i z)` برای H1 و H2؛ عامل مقیاس ایری `exp(zeta)`
برای Ai و مشتقش و `exp(-abs(real zeta))` برای Bi و
مشتقش با `zeta = 2/3 z^(3/2)`؛ لژاندر با عامل `(-1)^m`
و صورت‌های `'sch'` و `'norm'` با عامل‌های مستندشان؛
`gammainc` با `'scaledlower'` و `'scaledupper'` ضرب در
`Gamma(a+1)*exp(x)/x^a`؛ پارامتر `m` در `ellipj` و
`ellipke` در [0,1]؛ `erfinv` بیرون [-1,1] و `erfcinv`
بیرون [0,2] برابر NaN. شمارش عنصر‌به‌عنصر است؛ شکل
نادرست یا خطا به‌جای مقدار، همهٔ عناصر مرجع را
ناهمخوان می‌شمارد و ورودی نامعتبر یک عنصر شمرده می‌شود
و نشت خام پایتون (خطای غیر EvalError) نیز شکست است.

| | پیش از `ext_fuzz294` | پس از آن |
|---|---|---|
| جمع | 278 / 6234 | 8 / 6234 |
| هر بذر | 93 و 93 و 92 / 2078 | 3 و 3 و 2 / 2078 |

دلتای ناهمخوانی دقیقاً ۲۷۰ عنصر دو نام مستند گمشده
است: `polyvalm` ‏(135/135) و `convmtx` ‏(135/135)، هر دو
در `ext_fuzz294.py` ساخته و در فازر بی‌ناهمخوانی شدند.
`polyvalm(p,X)` چندجمله‌ای را روی ماتریس مربعی ارزیابی
می‌کند (`p(1)*X^n + ... + p(n+1)*I`، به روش هورنر) و
`convmtx(h,n)` ماتریس کانولوشن `(n+length(h)-1)×n` است
که `C*x` آن همان `conv(h,x)` ستونی است.

بخش‌های بی‌ناهمخوانی پس از اصلاح (شمار عنصر در پرانتز):
`polyval` ‏(480) و `polyval-mu` و `polyval-delta` و
`polyval-delta-y` (6 و 9 و 9)، `polyfit` ‏(30) و
`polyfit-mu-p` ‏(30) و `polyfit-mu` ‏(24) و `polyfit-S-R`
و `polyfit-S-Rtri` (هر یک 90) و `polyfit-S-df` و
`polyfit-S-normr` (هر یک 12) و `polyfit-ycols` ‏(18)،
`roots` ‏(48) و `roots-leading-zeros` ‏(3) و
`roots-constant-shape` ‏(6)، `poly` ‏(66) و `poly-empty`
‏(3) و `poly-matrix` ‏(12)، `polyder` ‏(66) و
`polyder-prod` ‏(36)، `polyint` و `polyint-k` (هر یک
111)، `compan` ‏(219)، `polyeig-shape` ‏(6) و
`polyeig-resid` ‏(27)، `conv` و `conv-col` (هر یک 264)
و `conv-same` ‏(156) و `conv-valid` ‏(69) و
`conv-valid-empty` ‏(36) و شکل‌های خالی conv (هر یک 6)،
`deconv-q` ‏(36) و `deconv-r` ‏(66) و صورت کوتاه (3 و
6)، `residue-rp` ‏(60) و `residue-k` ‏(9) و
`residue-kshape` ‏(12) و قطب تکراری (هر یک 6) و صورت
وارونه `residue-inverse-b` ‏(39) و `residue-inverse-a`
‏(42)، `gamma` ‏(30) و `gamma-complex` ‏(12) و
`gammaln` ‏(18) و `beta` و `betaln` (هر یک 15) و قطب‌ها
و NaN و Inf و شکل خالی (هر یک 3)، `gammainc` در هر پنج
صورت (هر یک 15) و `gammaincinv` و `gammaincinv-upper`
(هر یک 15)، `betainc` و `betainc-upper` و `betaincinv`
(هر یک 15) و دو سر بازه و پخش (هر یک 6)، `erf` و
`erfc` و `erfcx` و `erfi` (هر یک 24) و `erf-complex`
‏(12) و `erfinv` و `erfcinv` (هر یک 15) و دو سر و
بیرون بازه (هر یک 6)، هر چهار بسل J و Y و I و K و هر دو
هانکل با و بی مقیاس (هر یک 126) و صفرها و `ierr`،
`airy` در هر چهار k با و بی مقیاس (هر یک 18) و صورت
پیش‌فرض و `ierr`، `legendre` و `legendre-sch` و
`legendre-norm` (هر یک 192) و دو سر بازه (24) و ماتریس
X ‏(54 و شکل 9)، `ellipke-K` و `ellipke-E` (هر یک 12) و
`ellipke-1` ‏(6) و `ellipj` در هر سه خروجی (هر یک 45)،
`expint` ‏(15) و مختلط و منفی و صفر (12 و 6 و 3)،
`sinint` و `cosint` (هر یک 15) و منفی و صفر،
`fresnelc` و `fresnels` و `dawson` (هر یک 15)، `psi`
‏(15) و `psi` مرتبه‌های 0 تا 3 (هر یک 15) و `psi-neg`
‏(6)، `factorial` ‏(12) و سرریز (3)، و ورودی‌های
نامعتبر (108) — رشته، آرگومان اضافه، گزینهٔ نادرست،
درجهٔ منفی یا ناصحیح polyfit، دامنهٔ بیرون از قرارداد
در gammainc و betainc و legendre و airy و ellipj و
ellipke و factorial و psi و besselh و polyvalm و
convmtx — همه خطای EvalError می‌دهند، بی نشت خام.

## نقص‌های باقی‌مانده (هسته؛ ext حق بازتعریف ندارد)

هر دو در `test_fuzz294.py` با expectedFailure پین شده‌اند.

- **D1 — `polyarea` چندضلعی خودمتقاطع را رد می‌کند**
  (2/6؛ مربع واحد هر سه بذر گذشت، شش‌ضلعی تصادفی در دو
  بذر خطا داد). قرارداد مستند MathWorks جمع قدرمطلق
  بندکفشی (shoelace) است و برای خودمتقاطع نیز مقدار
  می‌دهد: `polyarea([0 1 1 0],[0 1 0 1])` پاپیونی است و
  دو لوبش خنثی می‌شوند و پاسخ 0 است؛ تراز خطای
  «چندضلعی خودمتقاطع است» می‌دهد.
- **D2 — شکل خالی `legendre`** ‏(6/6).
  `size(legendre(2,[]))` باید `[3 0]` باشد؛ تراز
  `[3 0 0]` می‌دهد، یعنی آرایه سه‌بعدی ساخته می‌شود.

## شمرده نشد (قرارداد نامطمئن)

`polyval` و `polyder` و `polyint` با ضرایب خالی؛
`roots([])` و ریشهٔ چندجمله‌ای صفر؛ `compan` ثابت؛
`polyfit` با درجه بزرگ‌تر یا برابر شمار نقطه‌ها؛ جهت
خروجی conv با بردار سطری و ستونی آمیخته و deconv ستونی؛
علامت gamma در قطب‌های صحیح منفی (فقط نامتناهی شمرده
شد)؛ `gammaln` و `betaln` آرگومان منفی؛ deconv بر
چندجمله‌ای صفر؛ roots با ضریب Inf یا NaN؛ delta با
`df = 0`. نام‌های جعبه‌ابزار نمادین (pochhammer و zeta
و lambertw و مانندشان) و `mpoles` این اجرا شمرده
نشدند، چون قرارداد عددی هسته نیستند یا صورت دقیقشان
در این اجرا شاهد مستقل نداشت.
