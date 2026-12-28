# گام ۷۸۲ — هستهٔ MATLAB Report Generator (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

خانواده پیش‌تر فقط نامزد ردشده بود (گام‌های ۷۳۴ و
۷۴۶ و ۷۵۴ و ۷۶۶ و ۷۷۸: API اصلی نقطه‌دار است و نام
سادهٔ مستند غایبش هفت شمرده شد) و هرگز فاز نشده بود.
این گام همان هفت نام سادهٔ مستند و غایب را می‌سازد و
نامزدهای نقطه‌دار صادقانه رد و در D8 ثبت شدند و
هیچ‌یک شبیه‌سازی نشد: mlreportgen.report.* (Report و
Chapter و TitlePage و TableOfContents و Section و
Figure و BaseTable) و mlreportgen.dom.* (Document و
Paragraph و Text و Heading و Table و Image) و
mlreportgen.ppt.* (Presentation و Slide) و
mlreportgen.finder.* و mlreportgen.utils.* و
rptgen.loadRpt و rptgen.cfr_* و هر matlab.* مرتبط.
غیبت هر هفت نام زیر پیش از ساخت در برابر mr.BUILTINS
راستی‌آزمایی شد (جمع کل هنگام بررسی ۶۳۰۱ بود و با
لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۷ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
خوانده شد: report بی آرگومان Report Explorer را
می‌گشاید و با فایل setup (.rpt) از آن گزارش می‌سازد؛
setedit فایل setup را در Report Explorer می‌گشاید؛
rptview گزارش را بر پایهٔ پسوند یا قالب (html و
html-file و docx و pdf) در نمایشگر مناسب نشان
می‌دهد و docx با قالب pdf به PDF بدل می‌شود؛
pptview ارائهٔ PowerPoint را می‌گشاید یا به PDF بدل
می‌کند؛ rptconvert فایل DocBook XML را به قالب
خواسته (پیش‌فرض HTML) با قالب یا stylesheet بدل
می‌کند و حالت‌های فهرستی ‎-domformatlist و
‎-templatelist و ‎-formatlist و ‎-stylesheetlist
دارد؛ docview سند Word را می‌گشاید و عملیات
updatefields و updatedocxfields و convertdocxtopdf
و showdocxaspdf و unlinkdocxsubdoc و printdoc و
savedoc و closedoc و closeapp را انجام می‌دهد و
[status, message] برمی‌گرداند؛ rpt2api فایل setup
را به برنامهٔ MATLAB با همان نام و پسوند .m بدل
می‌کند و گزینه‌های OpenScript و ClearWorkspace
دارد. موتور واقعی نیست: هیچ فایلی خوانده یا نوشته
نمی‌شود، هیچ گزارشی ساخته و هیچ سندی گشوده یا بدل
نمی‌شود و Generated و Viewed و Converted و Opened و
Status همیشه صفرند و هیچ موفقیتی جعل نشد؛ هستهٔ
تحلیلی درحافظه است (تجزیهٔ مسیر و پسوند و قالب و
نمایشگر و حالت و عملیات و گزینه‌ها، با Simulated
یک). این مرز در D1 تا D8 ثبت است. سیم‌کشی با glob
خودکار ext_*.py در mr.py است؛ mr.py دست نخورد و
وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۸۲ و ۱۷۸۲ و ۲۷۸۲) در برابر
مرجع مستقل در تست اجرا شد: در هر کیس نام و پیشوند
مسیر و پسوند setup و سند و قالب نمایش و پسوند ارائه
و حالت فهرستی rptconvert و قالب و قالب‌بند تبدیل و
زیرمجموعهٔ عملیات docview و مسیر هدف و دو گزینهٔ
rpt2api تصادفی ساخته شد و هر هفت تابع با طول و پایه
و پسوند و کد قالب و نمایشگر و حالت و شمار عملیات و
چک‌سام سنجیده شد؛ مرجع فرم بستهٔ مستقل است. نتیجه:
cases=270 elements=22950 mismatches=0
(پیش از ساخت هر ۷ نام غایب بود، پس ناهمخوانی
۲۲٬۹۵۰ به ۰ رسید). جریان مستند و سیزده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد:
۵ سبز و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۷)

report، setedit، rptview، pptview، rptconvert،
docview، rpt2api.

## نام‌های ردشده (۱۲، غلط‌حروف و پین‌شده در تست)

Report و rptView و pptView و docView و rptConvert و
rpt2API و setEdit و reports و rptviews و docviews و
rptconverter و seteditor؛ غیبتشان در تست نگهبان پین
شده است. نام‌های مستند ساخته‌نشده (API نقطه‌دار
mlreportgen.report.* و mlreportgen.dom.* و
mlreportgen.ppt.* و mlreportgen.finder.* و
mlreportgen.utils.* و rptgen.loadRpt و rptgen.cfr_*)
در مانده می‌مانند و در D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: شکل خروجی ساختار تحلیلی است؛ docview خروجی
  مستند [status, message] و rptconvert مسیر خروجی و
  حالت‌های فهرستی سلول یا جدول واقعی برنمی‌گردانند.
- D2: report و setedit هیچ Report Explorerای
  نمی‌گشایند و گزارشی ساخته نمی‌شود؛ Generated و
  Opened همیشه صفرند.
- D3: rptview و pptview هیچ نمایشگری نمی‌گشایند و
  تبدیل docx یا pptx به PDF انجام نمی‌شود؛ Viewed
  همیشه صفر است و نحو تبدیل pptview پیاده نشد.
- D4: rptconvert هیچ DocBook XMLای بدل نمی‌کند و
  حالت‌های فهرستی فهرست واقعی قالب و قالب‌بند و
  stylesheet برنمی‌گردانند؛ Converted صفر است و
  اعتبار قالب‌بند در برابر رجیستری واقعی سنجیده
  نمی‌شود.
- D5: docview هیچ عملیاتی در Word یا soffice انجام
  نمی‌دهد؛ عملیات فقط تجزیه و اعتبارسنجی می‌شوند و
  Status همیشه صفر است.
- D6: rpt2api هیچ فایل .mای نمی‌نویسد و مؤلفه‌ها و
  stylesheetهای XSL بدل نمی‌شوند؛ OpenScript و
  ClearWorkspace فقط پرچم تحلیلی‌اند.
- D7: هیچ فایل setupای خوانده نمی‌شود؛ گزینه‌های
  تولید (قالب و مکان خروجی) و وجود فایل و حل مسیر
  از خود فایل خوانده نمی‌شوند.
- D8 (مرز واقعی موتور): API نقطه‌دار
  mlreportgen.report.Report و
  mlreportgen.dom.Document و mlreportgen.ppt.* و
  mlreportgen.finder.* و mlreportgen.utils.* و
  rptgen.loadRpt و rptgen.cfr_* نیست؛ هیچ‌یک
  شبیه‌سازی نشدند و صادقانه غایب‌اند.
