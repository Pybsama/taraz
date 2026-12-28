# گام ۳۵۸ — فازینگ خانوادهٔ جدول و رده‌ای (Lane 2)

## شاهد و روش

`fuzz358_scratch.py` با سه بذر 358358 و 2718 و 42، شمارش
عنصری، در برابر حساب مستقل پایتون (گروه‌بندی و میانگین و مرتب‌سازی
و اتصال و شمارش رده با دست) و قرارداد مستند MathWorks (صفحات
table و array2table و cell2table و struct2table و table2array و
table2cell و table2struct و height و width و summary و sortrows و
rowfun و varfun و join و innerjoin و outerjoin و groupsummary و
groupcounts و categorical و countcats و reordercats و addcats و
mergecats نسخهٔ R2026b). مقدار مورد انتظار هر مورد فهرست تخت
عنصرهاست: شکل و نام متغیرها و نام سطرها و رده‌ها و پرچم ترتیبی و
هر خانهٔ داده یک عنصر؛ شکل نادرست یا خطا در فراخوانی معتبر همهٔ
عنصرهای مرجع را ناهمخوان می‌شمارد و ورودی ساختاری نامعتبر یک
عنصر است و باید `EvalError` بدهد (نشت خام پایتون ناهمخوان است).

چند اصلاح مرجع در راه ثبت شد و ادعای نادرست کنار رفت:
`reordercats` ترتیب جزئی نمی‌گیرد و neworder باید جایگشت کامل
رده‌ها باشد؛ `struct2table` روی ساختار اسکالر به‌صورت پیش‌فرض
از میدان‌های هم‌سطر جدول m سطری می‌سازد و `'AsArray',true`
جدول یک‌سطری است؛ `summary` از R2024b روی آرایهٔ عددی و
categorical هم ساختار آماری برمی‌گرداند؛ پیش‌فرض
`IncludeMissingGroups` در groupsummary درست است و گروه گمشده
دیده می‌شود؛ پیش‌فرض `MergeKeys` در outerjoin نادرست است و
متغیر کلید دو طرف جدا می‌آید؛ سطرهای innerjoin بر کلید مرتب
می‌شوند و در تساوی ترتیب چپ می‌ماند.

## موجودی و نام‌های تازه

از نام‌های مستند خانواده، table و array2table و struct2table و
table2array و table2struct و height و width و head و tail و
summary و sortrows و rowfun و varfun و join و innerjoin و
outerjoin و groupsummary و groupcounts و grouptransform و
groupfilter و findgroups و categorical و categories و
iscategorical و isordinal و isundefined و reordercats و
renamecats و addcats و removecats و mergecats و setcats و
countcats و istable و timetable و table2timetable و
timetable2table و addvars و removevars و renamevars و movevars و
splitvars و mergevars و convertvars و stack و unstack و pivot
موجود بودند. چهار نام به‌کلی نبود و در `ext_fuzz358.py` ساخته
شد: `cell2table` و `table2cell` و `iscategory` و `isprotected`.
شمار توابع داخلی از 3016 به 3020 رسید.

ساخته نشد (ماندهٔ صادقانه): `addprop` و `rmprop` ویژگی سفارشی
جدول‌اند و Properties هسته فقط سه میدان دارد، پس ساختنشان بدون
هسته خواندنی نیست؛ `readtimetable` و `writetimetable` خانوادهٔ
فایل‌اند؛ `rowfilter` کلاس پالایهٔ خواندن فایل است. هیچ‌یک در
شمارش نیامد.

قراردادهای نام‌های تازه: cell2table سلول m در n را جدول m در n
می‌کند و هر ستون سلول یک متغیر است؛ ستون همگن عددی double و
منطقی logical و متنی string و رده‌ای categorical و datetime و
duration می‌شود، ستون بردارهای عددی هم‌طول متغیر چندستونی و
ستون ناهمگن سلولی می‌ماند؛ گزینه‌های VariableNames و RowNames
و DimensionNames با نام یکتا و ناتهی و شمار درست. table2cell
جدول یا timetable را سلول m در n می‌کند (n شمار متغیرها)، نام
سطرها و زمان سطرها نمی‌آید و هر خانه مقدار آن سطر از متغیر است
(متغیر چندستونی خانهٔ برداری می‌دهد). iscategory برای هر نام
می‌گوید ردهٔ categorical هست یا نه و شکل خروجی شکل names است.
isprotected برای categorical ترتیبی درست و برای غیرترتیبی
نادرست است.

ماندهٔ صادقانهٔ نام‌های تازه: نام پیش‌فرض متغیرهای cell2table
در متلب از نام آرایهٔ ورودی می‌آید (C1 و C2) و ماژول نام ورودی
را نمی‌بیند و Var1 و Var2 می‌گذارد؛ گزینهٔ `'Protected',true`
در ساخت categorical هسته نادیده گرفته می‌شود و isprotected آن
را نمی‌بیند (D6).

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz358` | 21617 | 5342 |
| پس از آن | 21617 | 2678 |
| دلتا | — | 2664 |

دلتا دقیقاً عنصرهای بخش‌های چهار نام تازه است؛ هیچ بخش پیشین
بدتر نشد. 2678 ناهمخوانی مانده همه زیر D1 تا D9 است.

بخش‌های پاک، از جمله: ساخت table عددی و سلولی و منطقی و
categorical و string و متغیر چندستونی و نام سطرها، head و tail
با k صفر و بزرگ‌تر از ارتفاع، sortrows پیش‌فرض و نزولی و
categorical و ماندن نام سطرها، rowfun با OutputVariableNames و
uniform، varfun با mean و GroupingVariables، groupsummary با
پنج روش و گروه categorical و IncludeEmptyGroups، groupcounts
با Percent، ساخت categorical از سلول و عدد و valueset با
catnames و ترتیبی، مقایسه و unique و sort و min و max رده‌ای،
reordercats و renamecats و addcats و removecats و mergecats و
setcats صورت پایه، join با خروجی ib، addvars و removevars و
renamevars و movevars و convertvars، intersect و setdiff و
union و ismember جدولی، و 99 ورودی ساختاری نامعتبر از 111 مورد
در سه بذر با EvalError (12 مانده زیر D1 و D2 و D7 است).

## نقص‌های ماندهٔ هسته

ماژول ext_fuzz نمی‌تواند نام موجود را override کند، پس هر
نه نقص در نگهبان `expectedFailure` است.

### D1 — قرارداد ساخت جدول ناقص است (495 عنصر)

نام متغیر تکراری باید خطا باشد و تراز A_2 می‌سازد؛ متغیر
اسکالر کنار بردار باید خطا باشد («همهٔ متغیرها هم‌شمار سطر») و
تراز پخش می‌کند؛ نام متغیر با فاصله یا آغاز عددی از R2019b
مجاز است و تراز آن را A_B و x1C می‌کند؛ array2table گزینهٔ
RowNames را یا رد می‌کند یا خاموش نادیده می‌گیرد؛ struct2table
گزینه‌های AsArray و RowNames را رد می‌کند؛ DimensionNames در
table خاموش نادیده گرفته می‌شود.

```matlab
x=table([1;2],[3;4],'VariableNames',{'A','A'})  % مستند خطا، تراز A و A_2
x=table([1;2],3)                                % مستند خطا، تراز پخش اسکالر
x=array2table([1 2;3 4],'VariableNames',{'A','B'},'RowNames',{'r1','r2'})
% مستند نام سطرها r1 و r2، تراز بی‌نام سطر
```

### D2 — height و width آرایه‌ای و Properties ناقص است (81 عنصر)

از R2020b height و width روی هر آرایه کار می‌کند و تراز فقط
جدول می‌گیرد؛ Properties فقط سه میدان دارد و
VariableDescriptions و VariableUnits و Description نیست؛
RowNames سطری برمی‌گردد و مستند ستونی است؛ tail با k ناصحیح
خطا نمی‌دهد.

```matlab
x=height([1 2;3 4])                    % مستند 2، تراز خطا
x=width('abc')                         % مستند 3، تراز خطا
T=table([1;2]); x=T.Properties.VariableUnits  % مستند {''}، تراز خطا
```

### D3 — summary آماری و آرایه‌ای نیست (114 عنصر)

ساختار summary جدول فقط Type و Size دارد و Min و Median و Max
و Mean و Std و NumMissing متغیر عددی و Categories و Counts
متغیر categorical نیست؛ summary روی categorical و آرایهٔ عددی
به‌کل رد می‌شود.

```matlab
T=table([3;1;2]); s=summary(T); x=s.Var1.Min   % مستند 1، تراز خطا
c=categorical({'b';'a';'b'}); s=summary(c); x=s.Counts
% مستند [1;2]، تراز خطا
```

### D4 — اتصال‌ها گزینه و خروجی و ترتیب ناقص دارد (1115 عنصر)

outerjoin پیش‌فرض باید متغیر کلید دو طرف را جدا بیاورد
(K_Tleft و K_Tright) و تراز ادغام می‌کند؛ گزینه‌های Type و
MergeKeys و LeftKeys و RightKeys در innerjoin و outerjoin
نیست؛ خروجی‌های ileft و iright نیست؛ پسوند متغیر هم‌نام غیرکلید
_T1 و _T2 است و مستند _Tleft و _Tright؛ سطرهای innerjoin بر
کلید مرتب نمی‌شود و ترتیب چپ می‌ماند.

```matlab
A=table([1;2;3],[10;20;30],'VariableNames',{'K','X'});
B=table([2;3;4],[200;300;400],'VariableNames',{'K','Y'});
x=outerjoin(A,B)   % مستند K_Tleft و X و K_Tright و Y، تراز K و X و Y
x=outerjoin(A,B,'Type','left','MergeKeys',true)  % مستند جدول 2 سطری، تراز خطا
```

### D5 — grouptransform جدولی و findgroups رده‌ای نیست (57 عنصر)

grouptransform روی جدول رد می‌شود و findgroups روی categorical
رد می‌شود؛ هر دو مستند است.

```matlab
T=table([1;1;2],[10;20;30],'VariableNames',{'G','X'});
x=grouptransform(T,'G','mean','X')  % مستند X برابر [15;15;30]، تراز خطا
c=categorical({'b';'a';'b'}); x=findgroups(c)  % مستند [2;1;2]، تراز خطا
```

### D6 — ساخت categorical ناقص است (87 عنصر)

valueset عددی بی‌catnames باید نام رده را از خود مقدار بگیرد و
تراز نام می‌خواهد؛ catnames تکراری باید چند مقدار را در یک رده
ادغام کند و تراز خطا می‌دهد؛ categorical از datetime و
duration و ماتریس char نیست؛ فاصلهٔ آغاز و پایان متن بریده
نمی‌شود؛ گزینهٔ Protected خاموش نادیده گرفته می‌شود.

```matlab
c=categorical([10;20;10],[10 20 30])   % مستند رده‌های '10' و '20' و '30'، تراز خطا
c=categorical([1;2;3],[1 2 3],{'a','a','b'})  % مستند رده‌های a و b، تراز خطا
c=categorical({' b ';'a'})             % مستند رده‌های a و b، تراز ' b ' و a
```

### D7 — عملیات رده‌ای ناقص است (102 عنصر)

countcats روی ماتریس باید شمار هر ستون را بدهد و تراز شمار کل
می‌دهد؛ reordercats بی‌ورودی دوم (الفبایی) و با neworder عددی
نیست؛ renamecats دوورودی نیست؛ addcats گزینه‌های Before و
After ندارد و روی ترتیبی بی‌جایگاه باید خطا باشد و تراز به
پایان می‌افزاید؛ mergecats ترتیبی با رده‌های ناپیوسته باید
خطا باشد و تراز ادغام می‌کند؛ renamecats و removecats با نام
ناشناخته خطا نمی‌دهد.

```matlab
c=categorical({'b','a';'a','b'}); x=countcats(c)
% مستند [1 1;1 1]، تراز [2;2]
c=categorical({'b';'a';'c'}); d=addcats(c,'z','Before','b')
% مستند رده‌های a و z و b و c، تراز خطا
```

### D8 — وفاداری نوع در تبدیل‌ها نیست (624 عنصر)

table2array جدول تمام‌منطقی باید logical بدهد و تراز double
می‌دهد؛ table2struct متغیر سلولی را در خانهٔ سلول می‌پیچد و
مستند محتوای سلول را می‌دهد.

```matlab
x=table2array(table([true;false],[true;true]))  % مستند logical، تراز double
T=table([1;2],{'a';'b'},'VariableNames',{'A','C'});
s=table2struct(T); x=s(1).C                     % مستند 'a'، تراز {'a'}
```

### D9 — الحاق افقی نام تکراری را نمی‌رد (3 عنصر)

[T U] با نام متغیر تکراری باید خطای Duplicate باشد و تراز
A_2 می‌سازد.

```matlab
T=table([1;2],[3;4],'VariableNames',{'A','B'});
U=table([5;6],'VariableNames',{'A'}); V=[T U]  % مستند خطا، تراز A و B و A_2
```

## آزمون‌ها

`test_fuzz358.py`: ۱۳ آزمون، ۴ سبز و ۹ `expectedFailure`
سنجاق‌شده بر D1 تا D9.

## یادداشت ادغام برای هماهنگ‌کننده

تست هستهٔ DOCS-fa.md ایجاب می‌کند هر تابع داخلی در فهرست DOCS
باشد؛ چهار نام تازه (`cell2table` و `table2cell` و
`iscategory` و `isprotected`) هنوز در آن فهرست نیست و
افزودنشان با هماهنگ‌کننده است. این لاین DOCS-fa.md و PHASES و
BACKLOG و FUNCTIONS را دست نزد و کامیت نکرد.
