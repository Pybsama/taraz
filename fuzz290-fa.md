# گام ۲۹۰، لاین ۲ — فازینگ خانوادهٔ جبر خطی

شاهد: `fuzz290_scratch.py`، سه بذر 290290 و 2718 و 42،
در برابر NumPy به‌عنوان مرجع مستقل، سازگارشده با قرارداد
مستند MathWorks. مقدارهای یکتا (det و inv و pinv و rank و
norm و cond و مقدارهای تکین و ویژه و subspace و جواب
mldivide و linsolve) مستقیم سنجیده شدند؛ تجزیه‌هایی که
علامت و ترتیبشان یکتا نیست (lu و qr و chol و svd و eig و
balance و hess و schur و rsf2csf) با باقیماندهٔ بازسازی و
ساختار سنجیده شدند. ماتریس‌ها: خوش‌وضع، تکین و کم‌رتبه،
مستطیلی بلند و پهن، متقارن، مثبت معین، مختلط، صحیح،
بدوضع قطری، جایگشتی، صفر، و NaN و Inf آنجا که قرارداد
رفتار را معین می‌کند. شمارش عنصر‌به‌عنصر است؛ شکل نادرست
یا خطا به‌جای مقدار، همهٔ عناصر مرجع را ناهمخوان می‌شمارد.

| | پیش از `ext_fuzz290` | پس از آن |
|---|---|---|
| جمع | 1077 / 21399 | 621 / 21471 |
| هر بذر | 359 / 7133 | 207 / 7157 |

مخرج پس از اصلاح ۷۲ عنصر بزرگ‌تر است، چون زیربخش‌های
چهار نام تازه آنگاه شمرده می‌شوند؛ دلتای ناهمخوانی دقیقاً
۴۵۶ عنصر همان چهار نام است: csf2rsf ‏(108/108) و planerot
‏(120/120) و qrdelete ‏(96/96) و qrinsert ‏(132/132)،
همه در `ext_fuzz290.py` ساخته و در فازر بی‌ناهمخوانی شدند.

بخش‌های بی‌ناهمخوانی در هر دو اجرا (شمار عنصر در پرانتز):
det ‏(48) و det-nan و det-inf و det-empty (هر یک 3)، inv
‏(357) و inv-nan ‏(12) و inv-empty-shape ‏(6)، pinv ‏(429)
و pinv-tol ‏(858)، rank ‏(48) و rank-tol ‏(144)، cond ‏(54)
و cond-p ‏(48) و cond-fro ‏(24)، rcond ‏(24، تا ضریب 10)،
norm-vec ‏(60) و norm-vec-inf و norm-vec-neginf و
norm-vec-fro و norm-vec-default (هر یک 15) و norm-mat ‏(39)
و norm-mat-p ‏(117) و norm-nan و norm-inf و norm-empty و
norm-mat-badp و norm-mat-neginf (هر یک 3)، lu-recon و
lu2-recon و lu-vector و lu-U و lu-Ldiag (579 و 579 و 579 و
525 و 165) و lu-L ‏(561) و lu-P ‏(657) و lu-vector-perm
‏(60)، qr-recon و qr-econ-recon و qr-pivot-recon و qr-R
(هر یک 579) و qr-orth ‏(657) و qr-shape و qr-econ-shape
(هر یک 120) و qr-pivot-order ‏(108) و qr-pivot-perm ‏(60)،
chol و chol-lower و chol-upper-triangle و
chol-lower-triangle (هر یک 165) و chol-p0 ‏(15) و
chol-nonpd-p و chol-nonpd-Rshape و chol-nonpd-err (12 و 24
و 12)، svd-values و svd-vector (هر یک 165) و svd-recon و
svd-econ-recon (هر یک 579) و svd-orth ‏(657) و svd-shape و
svd-econ-shape (هر یک 180) و svd-vector-shape ‏(60)،
eig-values و eig-Vnorm (هر یک 165) و eig-recon و eig-left و
eig-Doff (هر یک 573) و eig-gen-recon ‏(66) و eig-gen-order
‏(15) و eig-vector-opt ‏(6)، mldivide و linsolve (هر یک
114) و mldivide-tall ‏(21) و mldivide-wide-resid ‏(12) و
mldivide-wide-basic ‏(6) و linsolve-rcond ‏(18) و
linsolve-LT و UT و POSDEF و SYM و RECT و TRANSA و badopt
(هر یک 6) و linsolve-UHESS ‏(9) و mldivide-dim ‏(3)،
orth-shape و null-shape و null-r-shape (هر یک 96) و
orth-orth ‏(273) و orth-span ‏(402) و null-resid و
null-r-resid (هر یک 90) و null-orth ‏(63) و orth-tol و
null-tol (هر یک 6)، subspace ‏(12)، balance-recon و
balance-noperm-recon و balance-noperm-diag (هر یک 252) و
balance-Tstruct و balance-noperm-Tstruct (هر یک 144) و
balance-Tpow2 و balance-noperm-Tpow2 (هر یک 72)، hess-recon
و hess-orth و hess-structure (هر یک 252)، schur-real و
schur-complex هر چهار زیربخش (هر یک 252)، rsf2csf هر سه
زیربخش (هر یک 27).

## موجودی نام‌ها

موجود و سنجیده‌شده: lu، qr، chol، svd، eig، inv، pinv،
det، rank، norm، cond، rcond، linsolve، mldivide (و عملگر
`\`)، orth، null، subspace، balance، hess، schur،
rsf2csf. غایب و مستند MathWorks، ساخته‌شده در
`ext_fuzz290.py`:

- `csf2rsf(Uc,Tc)` — تبدیل شور مختلط به شور حقیقی: جفت‌های
  مزدوج کنار هم روی قطر Tc بلوک‌های حقیقی 2×2 می‌شوند، U
  حقیقی متعامد، T حقیقی شبه‌بالامثلثی و U*T*U' همان
  Uc*Tc*Uc' است. جفت مزدوج ناکنار یا ماتریس نخست
  ناحقیقی خطای تمیز می‌دهد (رفتار MathWorks در این دو
  حالت از حافظهٔ قرارداد قطعی نیست و شمرده نشد).
- `planerot(x)` — چرخش گیونز: G متعامد/یکانی، y = G*x،
  ‏y(2) = 0 و |y(1)| = norm(x). علامت y(1) شمرده نشد
  (اینجا مثبت است؛ قرارداد علامت از حافظه قطعی نیست).
- `qrdelete(Q,R,j)` و `qrdelete(Q,R,j,'row')` — حذف ستون
  یا سطر j از A = Q*R و به‌روزرسانی تجزیه؛ صورت ستونی با
  چرخش‌های گیونز، صورت اقتصادی اندازهٔ اقتصادی تازه را
  نگه می‌دارد.
- `qrinsert(Q,R,j,x)` و `qrinsert(Q,R,j,x,'row')` — درج
  ستون یا سطر x در جای j و به‌روزرسانی تجزیه، همان قاعدهٔ
  اندازه.

نام مستندی که تأیید نشد و ساخته نشد: givens و rdf2cdf
(در حافظهٔ قرارداد MathWorks نیستند؛ planerot و cdf2rdf
هستند).

نکته‌های قرارداد نامطمئن که شمرده نشدند: cond و rcond و
pinv با NaN و Inf، inv با Inf، الگوی NaN در qr و lu،
subspace ماتریس صفر، rcond([]) و cond([])، شکل تهی eig و
svd و null، علامت planerot، الگوی دقیق علامت Inf در
وارون تکین (فقط نامتناهی‌بودن همهٔ درایه‌ها شمرده شد)، و
برآورد rcond فراتر از ضریب 10. ‏cond ماتریس تکین دقیق
Inf شمرده شد، نه مقدار متناهی بزرگِ گردکردن NumPy.

هم‌گام‌سازی لازم و انجام‌نشده (فایل مشترک، دست نخورد):
افزودن چهار نام به `DOCS-fa.md` و نمایه‌های
`FUNCTIONS-en.md` و `COVERAGE-fa.md`.

## نقص‌های کاتالوگ‌شده (همه در `test_fuzz290.py`
به‌صورت expectedFailure سنجاق شده‌اند)

هر هفت کلاس در builtin هسته‌اند و `ext_fuzz*` نمی‌تواند
آنها را بازتعریف کند؛ اصلاحشان کار هماهنگ‌کننده در
`mr.py` یا `ext_compat*` است.

- **D1 inv تکین ‏(93/93):** MathWorks هشدار می‌دهد و
  ماتریس Inf و NaN برمی‌گرداند؛ تراز خطا می‌دهد:
  `inv([1 2;2 4])` مستند نامتناهی، تراز «ماتریس تکین است
  و وارون ندارد».
- **D2 mldivide و linsolve تکین ‏(15/15 و 15/15):**
  MathWorks هشدار و جواب Inf و NaN می‌دهد؛ تراز بی‌هشدار
  جواب کمترین نرم متناهی می‌دهد (در راهنمای mldivide
  خودش هم نوشته است): `[1 2;2 4]\[1;2]` مستند نامتناهی،
  تراز `[0.2;0.4]`.
- **D3 balance با 'noscale' ‏(252/252):** گزینهٔ مستند
  دوم balance است (فقط جایگشت، بی مقیاس)؛ تراز فقط
  'noperm' را می‌شناسد و خطا می‌دهد:
  `balance([0 1;2 0],'noscale')`.
- **D4 schur تعمیم‌یافته ‏(108/108):**
  `[AA,BB,Q,Z] = schur(A,B)` مستند است؛ تراز schur را
  دوخروجی می‌داند و خطا می‌دهد.
- **D5 hess تعمیم‌یافته ‏(108/108):**
  `[AA,BB,Q,Z] = hess(A,B)` مستند است (AA هسنبرگ بالا، BB
  بالامثلثی)؛ تراز hess را تک‌ورودی می‌داند و خطا می‌دهد.
- **D6 تهی hess و schur و balance ‏(6/6 هر یک):** هر سه
  روی `[]` خروجی تهی 0×0 مستند دارند؛ تراز «ماتریس مربعی
  ناتهی لازم است» خطا می‌دهد.
- **D7 det و inv متن و ورودی اضافه ‏(12/117 بخش
  invalid):** `det('a')` و `inv('a')` نشت خام پایتون
  می‌دهند (`AttributeError: 'str' object has no attribute
  'ndim'`) و `det(A,5)` و `inv(A,5)` ورودی اضافه را
  بی‌صدا نادیده می‌گیرند. بقیهٔ 105 کیس invalid تمیزند.
