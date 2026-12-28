# گام ۷۸۵ — سازگاری MATLAB Report Generator متلب (لاین ۱)

نقص‌های D1 تا D8 کاتالوگ fuzz782-fa.md در
ext_compat785.py رسیدگی شد: ۵ نام تازهٔ مستند رسمی
MathWorks (normalizeString و makeSingleLineText و
capitalizeFirstChar و normalizeLinkID و findFile، هر پنج
ابزار mlreportgen.utils.* که مثال رسمی‌شان پس از
import mlreportgen.utils.* با نام ساده است؛ غیبت هر ۵ پیش از
ساخت در برابر mr.BUILTINS با جمع کل ۶۳۴۹ راستی‌آزمایی شد و
جمع با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۵ است) و ۷ override (هر ۷ نام گام ۷۸۲)؛ ثبت با glob خودکار
ext_compat* پس از ext_fuzz782، mr.py دست نخورد و وابستگی
تازه‌ای افزوده نشد. سبد فازینگ گام ۷۸۲ عیناً حفظ شد و در
بازاجرا ۲۷۰ کیس و ۲۲٬۹۵۰ عنصر و ناهمخوانی ۰ داد؛ فقط رفتار
واقعیِ قابل‌سنجش و میدان‌های صادقانه افزوده شد. هیچ موفقیتی
جعل نشد: Generated و Viewed و Converted و Opened و Status و
Written و ExecutedOps همیشه صفرند و هیچ فایل و گزارش و
نمایشگری ساخته یا گشوده نمی‌شود.

D1 نیمه‌بسته: docview با دو خروجی شکل مستند
[status, message] را واقعاً می‌دهد (status صفر صادقانه و
message علت انجام‌نشدن) و تک‌خروجی‌اش ساختار گام ۷۸۲ با
Message و Operations سلولی است و rptconvert میدان
OutputPath برنامه‌ریزی‌شده و List سلولی دو ستونی دارد؛
تک‌خروجی rptconvert همچنان ساختار است نه مسیر یا سلول مستند
و سنجاق ماند. D2 نیمه‌بسته: report و setedit وجود و اندازهٔ
واقعی فایل setup روی دیسک را می‌سنجند (SetupExists و
SetupBytes) و ExplorerOpen صفر صادقانه است؛ Report Explorer
گشوده و گزارشی ساخته نمی‌شود و Generated و Opened صفر
ماندند و سنجاق ماند. D3 نیمه‌بسته: rptview و pptview وجود و
اندازهٔ واقعی فایل و نام نمایشگر (ViewerName) و مسیر PDF
برنامه‌ریزی‌شده (PlannedPdfPath و PdfExists واقعی) دارند؛
نمایشگری گشوده و تبدیل docx یا pptx به PDF انجام نمی‌شود،
نحو تبدیل pptview همچنان پیاده نشد و Viewed صفر ماند و
سنجاق ماند. D4 نیمه‌بسته: rptconvert برای ‎-domformatlist
فهرست شناختهٔ قالب‌های DOM (html و html-file و docx و pdf)
و برای ‎-formatlist قالب‌های legacy شناختهٔ rtf و db را در
List دو ستونی می‌دهد و گزینهٔ افزودهٔ مستند ‎-view و ‎-quiet
و ‎-verbose را اعتبارسنجی و پرچم می‌کند و وجود واقعی منبع و
خروجی برنامه‌ریزی‌شده را می‌سنجد؛ فهرست قالب‌بند و
stylesheet از رجیستری واقعی خوانده نمی‌شود (List خالی،
ListComplete و RegistryQueried صفر) و هیچ DocBookای بدل
نمی‌شود و Converted صفر ماند و سنجاق ماند. D5 نیمه‌بسته:
docview عملیات را سلولی ثبت و سکوی واقعی و وجود واقعی
soffice روی PATH را می‌سنجد (Platform و SofficeAvailable) و
ExecutedOps صفر است؛ هیچ عملیاتی در Word یا soffice انجام
نمی‌شود و Status صفر ماند و سنجاق ماند. D6 نیمه‌بسته:
rpt2api وجود و اندازهٔ واقعی منبع و هدف و متن اسکلت برنامهٔ
‎.m در حافظه (ProgramText و ProgramLength و ProgramLines،
فقط نظر و بی‌مؤلفهٔ بدل‌شده) دارد؛ فایلی نوشته نمی‌شود و
Written و ComponentsConverted و Converted صفرند و سنجاق
ماند. D7 نیمه‌بسته: report میدان FormatCode صفر به معنای
نامشخص و Format و OutputPath تهی و SetupRead صفر دارد و
وجود واقعی setup را می‌سنجد و findFile مسیر واقعی فایل را
در پوشهٔ جاری می‌یابد؛ گزینه‌های تولید از خود فایل setup
خوانده نمی‌شوند و سنجاق ماند. D8 نیمه‌بسته: پنج ابزار
mlreportgen.utils.* با نام سادهٔ پس از import ساخته شد و
واقعاً کار می‌کنند (normalizeString فاصله‌های اضافی را
می‌فشرد، makeSingleLineText خط‌ها و سلول متن‌ها را
می‌چسباند، capitalizeFirstChar حرف نخست را بزرگ می‌کند،
normalizeLinkID پیشوند mw_ و هش MD5 است، findFile مسیر
کامل را با FileExtensions و FileMustExist می‌یابد)؛ نحو
نقطه‌دار mlreportgen.report.Report و
mlreportgen.dom.Document و mlreportgen.ppt.* و
mlreportgen.finder.* و mlreportgen.utils.* و rptgen.loadRpt
و rptgen.cfr_* نیست و سنجاق ماند. حدس‌های برچسب‌خورده در
docstring فایل‌اند: نام سادهٔ ابزارهای utils به جای نحو
نقطه‌دار یا import واقعی، جست‌وجوی findFile فقط در پوشهٔ
جاری به جای مسیر MATLAB و خطا هنگام نیافتن با FileMustExist
یک، فشردن هر رشتهٔ فاصله در normalizeString به یک فاصله،
بازگشت متن ساده به جای حفظ نوع string و char، فهرست جزئی
قالب‌های DOM و legacy با ListComplete صفر، نگاشت html-file
به پسوند html در OutputPath برنامه‌ریزی‌شده، متن اسکلت
rpt2api به جای برنامهٔ بدل‌شده از مؤلفه‌ها، و میدان‌های
شبیه‌سازی SetupExists و SetupBytes و ExplorerOpen و
FileExists و FileBytes و ViewerName و PlannedPdfPath و
PdfExists و OutputPath و OutputExists و List و ListCount و
ListComplete و RegistryQueried و FormatKnown و TemplateKnown
و View و Quiet و Verbose و Message و Operations و
ExecutedOps و Platform و SofficeAvailable و SourceExists و
SourceBytes و TargetExists و TargetBytes و Written و
ProgramText و ProgramLength و ProgramLines و
ComponentsConverted و Skeleton و FormatCode و Format و
SetupRead. هیچ معنای ساختگی تمام‌بسته اعلام نشد.

۱ پین test_fuzz782 برداشته شد (D7، چون report اکنون میدان
FormatCode صفر صادقانه دارد و پین موفقیت غیرمنتظره داد) و
۷ پین ماند (D1 تا D6 و D8)؛ آن نگهبان اکنون ۱۲ تست دارد.
فازینگ خود گام: ۱۸۰ کیس و ۶٬۶۶۰ عنصر، ناهمخوانی ۰، سه بذر
۷۸۵ و ۱۷۸۵ و ۲۷۸۵، در برابر مرجع مستقل وجود فایل و نام
نمایشگر و مسیر برنامه‌ریزی‌شده و شمار فهرست و پرچم گزینه‌ها
و عملیات docview و اسکلت rpt2api و خروجی دقیق پنج ابزار
utils و صفرهای Generated و Viewed و Converted و Status و
Written؛ بازاجرای سبد ۷۸۲: ۲۷۰ کیس و ۲۲٬۹۵۰ عنصر،
ناهمخوانی ۰. نگهبان test_compat785: ۲۱ تست (۱۳ سبز و
۸ سنجاق مانده: شکل تک‌خروجی rptconvert، تولید واقعی،
نمایشگر واقعی، رجیستری کامل قالب‌بند، عملیات Word، فایل
‎.m نوشته‌شده، خواندن فایل setup، رابط نقطه‌دار
mlreportgen.*) و test_fuzz782: ۱۲ تست (۵ سبز و ۷ سنجاق)؛
مجموع هر دو ۳۳ تست با ۱۸ سبز و ۱۵ سنجاق، و بازاجرای دوم
نیز همان نتیجه را داد.
