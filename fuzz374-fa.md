# گام ۳۷۴ — فازینگ خانوادهٔ ورودی/خروجی فایل متنی (Lane 2)

شاهد: `fuzz374_scratch.py`، سه بذر 374374 و 2718 و 42،
۱۸٬۱۱۱ عنصر و ۱٬۰۰۹ کیس در برابر معنای فایل Python و قرارداد
مستند MathWorks؛ هرجا دو مرجع جدا شدند MathWorks حاکم است:
شکست fopen شناسهٔ ‎-1‎ با پیام است نه خطا، fread و fwrite
ستون‌محورند، fscanf قالب را تکرار و sizeA را ستون‌محور پر
می‌کند و `%*d` انتساب را سرکوب می‌کند، textscan برای هر مشخصه
یک سلول می‌دهد، readlines خط تهی را پیش‌فرض رد می‌کند،
copyfile و movefile و fileattrib با `[status,msg]` شکست را
گزارش می‌کنند نه با خطا، آفست dlmread و csvread صفرمبناست،
delete فایل نبوده هشدار می‌دهد و ادامه می‌یابد، exist پوشه با
نوع `'file'` هفت است و load فایل ASCII عددی ماتریس می‌دهد.
پیش از `ext_fuzz374.py` ناهمخوانی ۱۱٬۸۹۴ عنصر بود و پس از آن
۱٬۳۵۱؛ مانده فقط D1 تا D11 است. بخش‌های
fopen/fprintf/fgetl/fgets/feof/ftell/fseek/frewind و
readmatrix/writematrix/readcell/writecell و
fileparts/fullfile/exist/dir و mkdir/rmdir/cd/pwd و
save/load فایل .mat بی‌ناهمخوانی گذشتند.

هجده نام مستند غایب در `ext_fuzz374.py` ساخته شد و توابع از
۳۰۳۱ به ۳۰۴۹ رسید: `fileread` و `fscanf` و `textscan` و
`readlines` و `writelines` و `readvars` و `copyfile` و
`movefile` و `fileattrib` و `type` و `importdata` و
`dlmread` و `dlmwrite` و `csvread` و `csvwrite` و `setenv` و
`detectImportOptions` و `delimitedTextImportOptions`.
ماندهٔ صادقانه: دو گزینهٔ وارداتی در تراز struct با فیلدهای
اصلی‌اند نه شیء واقعی متلب و readmatrix آن‌ها را نمی‌خورد؛
dlmwrite و csvwrite دقت پیش‌فرض مستند پنج رقم معنادار را
دارند. نگهبان `test_fuzz374.py` هجده تست دارد: هفت پاس و
یازده پین expectedFailure برای D1 تا D11.

## D1 — fread با Inf خطای خام Python می‌دهد (۳۱۲ عنصر)

`x=fread(fid,Inf,'uint8')` به‌جای خواندن تا پایان فایل
`OverflowError: cannot convert float infinity to integer`
می‌دهد؛ خطای خام است نه EvalError و اندازهٔ مستند Inf را
می‌شکند. بازتولید کمینه: فایل سه‌بایتی، fopen خواندنی،
fread با Inf و 'uint8'.

## D2 — دقت‌های fread و fwrite ناقص‌اند (۲۷۶ عنصر)

فقط 'uint8' و 'char' و 'double' پذیرفته‌اند؛ دقت‌های مستند
'int16' و مانند آن (int8/int32/int64 و uint16/uint32/uint64 و
single و صورت‌های ستاره‌دار) خطای «پشتیبانی نمی‌شود» می‌دهند.
بازتولید: `fwrite(fid,[258 -1],'int16')` و خواندن همان با
`fread(fid,2,'int16')`.

## D3 — پرس‌وجوی fopen(fid) نیست (۹۳ عنصر)

`[filename,permission]=fopen(fid)` خطای «fopen('data.txt',
'r')» می‌دهد؛ قرارداد مستند نام فایل و اجازهٔ شناسهٔ باز را
برمی‌گرداند (و machinefmt و encoding در خروجی سوم و چهارم).
`fopen('all')` کار می‌کند.

## D4 — writematrix گزینهٔ WriteMode ندارد (۳۶۱ عنصر)

`writematrix(A,file,'WriteMode','append')` خطای «گزینهٔ
ناشناخته» می‌دهد؛ افزودن به فایل موجود صورت مستند است و
writecell و writetable نیز همین گزینه را دارند.

## D5 — readtable سطر نخست عددی را سربرگ می‌گیرد (۱۴۱ عنصر)

فایل CSV بی‌سربرگ `1,2 / 3,4` جدولی با نام‌های ساخته از سطر
نخست و فقط یک سطر داده می‌دهد؛ قرارداد مستند نام‌های Var1 و
Var2 و هر دو سطر داده است.

## D6 — Range در readmatrix نسبت به داده است نه فایل (۴۵ عنصر)

در فایل سربرگ‌دار `a,b / 1,2 / 4,5` گزینهٔ
`'Range',[2 1 3 2]` سطرهای دادهٔ دوم و سوم را می‌دهد؛
محدودهٔ مستند سطرهای خود فایل است و باید `[1 2;4 5]` بدهد.

## D7 — load ASCII و save با '-ascii' نیست (۸۴ عنصر)

`x=load('data.txt')` روی فایل عددی متنی خطای «فایل .mat تراز
نیست» می‌دهد و `save(file,'a','-ascii')` گزینهٔ ناشناخته
است؛ هر دو صورت مستند خواندن و نوشتن متن ساده‌اند.

## D8 — delete فایل نبوده خطاست نه هشدار (۹ عنصر)

`delete('nope.txt')` EvalError می‌دهد و اجرا می‌ایستد؛
قرارداد مستند هشدار «فایل پیدا نشد» و ادامهٔ اجراست.

## D9 — exist نوع 'class' و پوشه با 'file' (۱۲ عنصر)

`exist('double','class')` خطای نوع ناشناخته می‌دهد (مستند:
۸) و `exist(folder,'file')` صفر می‌دهد (مستند: ۷).

## D10 — fileparts با اسلش پایانی (۱۵ عنصر)

`[p,n,e]=fileparts('/a/b/')` مقدار p='/a/b' و n='' می‌دهد؛
قرارداد مستند p='/a' و n='b' و e='' است.

## D11 — پیام mkdir پوشهٔ موجود تهی است (۳ عنصر)

`[s,m]=mkdir(existing)` وضعیت ۱ درست می‌دهد ولی m تهی است؛
قرارداد مستند پیام «Directory already exists.» را می‌دهد.
