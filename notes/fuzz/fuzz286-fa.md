# گام ۲۸۶، لاین ۲ — فازینگ خانوادهٔ متن و رشته

شاهد: `fuzz286_scratch.py`، سه بذر 286286 و 2718 و 42،
۲۴٬۵۴۹ عنصر در برابر معنای پایتون `str` و `re` سازگارشده با
قرارداد مستند MathWorks. شمارش عنصر‌به‌عنصر است؛ نوع یا شکل
خروجی نادرست همهٔ عناصر آن خروجی را ناهمخوان می‌شمارد و
خروجی تهی یک عنصر شمرده می‌شود.

| | پیش از `ext_fuzz286` | پس از آن |
|---|---|---|
| جمع | 3371 / 24549 | 2825 / 24549 |

دلتا دقیقاً ۵۴۶ عنصر دو نام ساخته‌شده است: splitlines
‏(540/540) و newline ‏(6/6، با و بی پرانتز).
بخش‌های بی‌ناهمخوانی در هر دو اجرا: contains و startsWith و
endsWith و matches (هر یک 1008)، count ‏(984)، strcmp و
strcmpi و strncmp (هر یک 720)، lower و upper و strtrim و
reverse و deblank (هر یک 576)، split و split-dim2 و
strsplit-nocollapse (هر یک 600)، strsplit ‏(474)، regexp-start
و regexp-end و regexp-match و regexpi (هر یک 331)، sscanf
‏(317) و sscanf-size ‏(104)، compose-string ‏(300)، strip
‏(288)، regexp-split ‏(278)، string-cell ‏(270)، strfind
‏(232)، strrep و replace و erase (هر یک 210)، extractBefore-pos
و extractAfter-pos و insertBefore-pos (هر یک 180)، blanks و
pad و num2str-fmt و num2str-int و strjoin و join و join-col و
strtok و strtok-rest (هر یک 150)، regexp-tokens و
regexp-tokenExtents (هر یک 149)، split-ws ‏(135)،
join-matrix-dim2 ‏(120)، eraseBetween و replaceBetween (هر
یک 120)، isstring و ischar (هر یک 180)، char-code و
string-num (هر یک 90)، regexprep و regexprep-dollar (هر یک
75)، replace-multi ‏(60)، sprintf-recycle ‏(45)،
contains-patarray و matches-patarray (هر یک 42)، strncmpi
‏(30) و regexp-once ‏(180).

## موجودی نام‌ها

موجود و سنجیده‌شده: contains، startsWith، endsWith، strfind،
strrep، replace، split، join، strcat، strcmp، strcmpi،
strncmp، strncmpi، lower، upper، strtrim، strip،
extractBefore، extractAfter، extractBetween، erase،
eraseBetween، replaceBetween، insertBefore، insertAfter،
count، regexp، regexprep، regexpi، sprintf، sscanf، num2str،
str2double، compose، pad، reverse، matches، blanks، deblank،
strjust، strtok، strsplit، strjoin، cellstr، char، string،
isstring، ischar، append (موجود اما به معنای سیگنال، D1).
غایب و مستند MathWorks، ساخته‌شده در `ext_fuzz286.py`:
splitlines و newline — هر دو در فازر 0 ناهمخوانی.
نام مستندی که تأیید نشد و ساخته نشد: prepend (در حافظهٔ
قرارداد MathWorks نیست؛ append هست و prepend را نمی‌توان
سند کرد).

نکته‌های قرارداد نامطمئن که شمرده نشدند: دقت پیش‌فرض num2str
برای غیرصحیح (فقط فرم precision و format و صحیح شمرده شد)،
`sprintf('%d',3.7)` و بازیافت ناکامل قالب، count الگوی تهی،
خط تازهٔ پایانی در splitlines، lower و upper غیر ASCII
(ß)، توکن `${n}` در regexprep، شکل خروجی‌های تهی عددی
(1x0 در برابر 0x0)، و split بردار نویسه‌ای در برابر سلول.

هم‌گام‌سازی لازم و انجام‌نشده (فایل مشترک، دست نخورد):
افزودن دو نام به `DOCS-fa.md` و نمایه‌های `FUNCTIONS-en.md`
و `COVERAGE-fa.md`.

## نقص‌های کاتالوگ‌شده (همه در `test_fuzz286.py`
به‌صورت expectedFailure سنجاق شده‌اند)

- **D1 برخورد نام append ‏(120/120):** append رشته‌ای
  مستند است، اما append تراز مال سیگنال‌هاست و
  `append("a  ","b")` خطای «عدد اسکالر نیست» می‌دهد.
- **D2 strcat سلول و فاصلهٔ پایانی رشته ‏(360/360 و
  95/120):** strcat سلول‌آرایه را رد می‌کند؛ و برای رشته
  فاصلهٔ پایانی را می‌بُرد، حال آنکه بُرش مال char و cellstr
  است و رشته نگه می‌دارد: `strcat("a  ","b")` مستند `"a  b"`،
  تراز `"ab"`.
- **D3 extract گمشده ‏(extractBefore و extractAfter هر یک
  89/180):** الگوی نیافته برای ورودی رشته‌ای `<missing>`
  است؛ تراز رشتهٔ تهی می‌دهد:
  `extractBefore("hello","z")` مستند missing، تراز `""`.
- **D4 extractBetween چندتایی و گمشده ‏(134/147 و
  Boundaries inclusive هم 134/147):** همهٔ میان‌ها آرایهٔ
  ستونی است و نیافته missing؛ تراز فقط نخستین را می‌دهد و
  نیافته تهی است: `extractBetween("a[b]c[d]e","[","]")`
  مستند `["b";"d"]`، تراز `["b"]`.
- **D5 insert الگو فقط نخستین ‏(insertBefore و insertAfter
  هر یک 50/180):** درج در هر رخداد الگوست؛ تراز فقط نخستین:
  `insertBefore('foo-bar-baz','-','X')` مستند
  `'fooX-barX-baz'`، تراز `'fooX-bar-baz'`.
- **D6 بُعد پیش‌فرض join ماتریس ‏(180/180):** بُعد پیش‌فرض
  نخستین بُعد ناتک‌عنصری (۱) است؛ تراز همیشه سطری می‌چسباند:
  `join(["a" "b";"c" "d"],"-")` مستند `["a-c" "b-d"]`، تراز
  `["a-b";"c-d"]`. فرم dim صریح درست است (0/120).
- **D7 دقت num2str ‏(150/150):** `num2str(A,precision)`
  مستند است؛ تراز آن را قالب می‌خواند و خطای خام sprintf
  نشت می‌دهد: `num2str(pi,10)` مستند `'3.141592654'`.
- **D8 مختلط str2double ‏(24/150):** `str2double('3+4i')`
  مستند `3+4i` و `'4i'` مستند `4i` است؛ تراز NaN می‌دهد.
- **D9 نوع compose نویسه‌ای ‏(300/300):** compose آرایهٔ
  رشته‌ای برمی‌گرداند؛ تراز با formatSpec نویسه‌ای سلول
  می‌دهد (در سند خود تراز همین آمده است؛ انحراف از قرارداد
  MathWorks است، نه از سند خودش).
- **D10 شکل cellstr و char آرایه‌ای ‏(هر یک 270/270):**
  `cellstr(["a" "bb"])` هم‌شکل ورودی `{'a','bb'}` است؛ تراز
  ستونی می‌دهد. `char(["ab" "c"])` ماتریس نویسه‌ای
  پرشدهٔ 2x2 است؛ تراز سلول می‌دهد (ماتریس نویسه‌ای در
  تراز نیست).
- **D11 پرکردن strjust سلول ‏(214/450):** عناصر سلول تا
  پهنای بلندترین پر می‌شوند؛ تراز هیچ پر نمی‌کند:
  `strjust({'a','bb'},'right')` مستند `{' a','bb'}`.
- **D12 strip آرایهٔ الگو و سمت نامعتبر ‏(36/36 و 3/48):**
  الگوی strip می‌تواند آرایهٔ رشته‌ای باشد
  (`strip('abhiab','both',{'a','b'})` مستند `'hi'`، تراز
  خطا)؛ و سمت نامعتبر پذیرفته و نویسه خوانده می‌شود:
  `strip('hi','middle')` تراز `'h'` می‌دهد، مستند خطاست.
- **D13 توکن `$&` در regexprep ‏(75/75):** `$&` کل تطابق
  است؛ تراز عیناً می‌نشاند:
  `regexprep('a1b2','[0-9]','<$&>')` مستند `'a<1>b<2>'`.
- **D14 sprintf بی‌علامت و کد و فرم `#` ‏(unsigned
  ‏72/72، code ‏72/72، altform ‏36/36 و 1/210):**
  `sprintf('%u',-1)` مستند `'4294967295'` و `'%x'` مستند
  `'ffffffff'` است، تراز `'-1'`؛ `sprintf('%s',65)` مستند
  `'A'` و `sprintf('%d','a')` مستند `'97'` است، تراز
  `'65'` و خطا؛ `sprintf('%#o',8)` مستند `'010'` است،
  تراز `'0o10'` پایتونی.
