# گام ۷۲۵ — سازگاری SerDes Toolbox (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz722-fa.md در ext_compat725.py
رسیدگی شد: ۱۷ نام تازهٔ مستند (pulse2stateye و
eyeDiagramSI و eyeContour و چهارده تابع سنجش چشم و
findall؛ غیبت هر ۱۷ پیش از ساخت با جمع کل ۵۷۱۴
راستی‌آزمایی شد) و ۲۲ override (یازده تابع jitter و
timingError، pulse2pda، چهار سازندهٔ eyeMask، و class و
isa و isobject و properties و margin و plot)؛ ثبت با
glob خودکار ext_compat*.py، mr.py دست نخورد. D1
هیسترزیس DebounceGain و DebounceHold با بازهٔ مستند
[0,1] اعمال شد (پهنای باند حدس برچسب‌خورده، چون معادلهٔ
سند تصویر است)؛ D2 آستانهٔ هیستوگرامی مستند با Otsu و
استنتاج SymbolTime حدس برچسب‌خورده؛ D3 eyeMask با Shape
از نوع polyshape و ویژگی‌های مستند w1 و w2 و h و
OptimizeTime و TimeUnit و aliasهای Width و Height و
Width2 گام ۷۲۲؛ D4 pulse2stateye با توزیع دقیق ISI و
ClockIndex، بین‌بندی Hula-Hoop حدس؛ D5 eyeDiagramSI و
eyeContour و خانوادهٔ سنجش چشم روی موج تاخورده،
SParameterChannel و eyeMaskFromFile ساخته نشدند؛ D6
بستهٔ serdes.* بدون دست‌کاری mr.py شدنی نیست و ماند؛
D7 مثال رسمی pulse2pda با legend بالا و پایین نشان داد
E ماتریس N در ۲ درست است و پین بردار حدسی بود و برداشته
شد و D الگوی بالای مستند شد؛ D8 Plot رسم می‌کند و
findall آن را می‌یابد، امضاهای jitterPeriodic و
jitterSinusoidal به [a,f,p] مستند درآمد و آستانه‌های
PAM و FutureSymbols پیش‌فرض مستند اعمال شد. ۷ پین
test_fuzz722 برداشته و ۱ پین ماند (D6)؛ فهرست ردشده‌های
آن از ۲۵ به ۹ رسید و مرجع D سبد به الگوی مستند اصلاح
شد. فازینگ خود گام: ۲۴۰ کیس و ۱٬۶۸۰ عنصر، ناهمخوانی ۰،
سه بذر ۷۲۵/۱۷۲۵/۲۷۲۵؛ بازاجرای پیکرهٔ ۷۲۲: ۰ از
۸۹٬۲۵۱ (۲۷۰ کیس). نگهبان test_compat725: ۱۹ تست (۸ پین
مانده: صورت برهنهٔ eyeDiagramSI و eyeMask، بستهٔ
serdes.*، SParameterChannel، eyeMaskFromFile، فهرست
دقیق ویژگی‌های eyeMask، فراخوانی شیء eye(data)،
methods) و test_fuzz722: ۶ تست (۱ پین). هیچ معنای
ساختگی تمام‌بسته اعلام نشد؛ حدس‌ها در docstring فایل
برچسب خورده‌اند.
