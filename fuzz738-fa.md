# گام ۷۳۸ — هستهٔ SimBiology Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها با grep در PHASES-fa.md و BACKLOG-fa.md و
فهرست fuzz*.md سنجیده شدند: Simulink Design Verifier
نام سادهٔ sldv* کمتر از بیست دارد و Polyspace و HDL
Verifier و Simulink PLC Coder نیز نام سادهٔ مستند
غایبِ دست‌کم بیست‌تایی نمی‌دهند و Simulink Real-Time
و Simulink Design Optimization و Model-Based
Calibration Toolbox و Embedded Coder APIشان تقریباً
سراسر نقطه‌دار است (slrealtime.* و sdo.* و mbc.* و
coder.* که به BUILTINS نمی‌رسند)؛ هر هشت صادقانه رد
شدند و SimBiology برگزیده شد که در هیچ فاز پیشین
نیامده بود. غیبت هر ۳۰ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۸۸۵
بود و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۳۰ است). قرارداد هر نام از صفحه‌های رسمی
MathWorks SimBiology خوانده شد: sbiomodel و
addcompartment با ظرفیت و addspecies با مقدار نخستین
و addparameter و addreaction با رشتهٔ واکنش
'A -> B' و 'null' و برگشت‌پذیر '<->' و addevent با
trigger و action و sbiovariant و addvariant و
addcontent با محتوای {'parameter','k','Value',v} و
sbiodose با 'schedule' و 'repeat' و TargetName و
Amount و Time و Rate و Interval و RepeatCount و
adddose و addobservable و addconfigset و
sbioconfigset با StopTime و SolverType و getvariant و
getdose و getconfigset و sbioselect با جفت‌های 'Type'
و 'Name' و sbiosimulate با خروجی SimData یا
[t,x,names] و آرگومان دوز و واریانت و sbiosteadystate
و sbiofit و sbioensemblerun و sbioensemblestats و
sbioaccelerate و sbioexport و sbioimport و
sbiosaveproject و sbioloadproject و sbioroot و
selectbyname. موتور واقعی SimBiology نیست: رجیستری
درون‌حافظه‌ای با انتگرال RK4 روی شبکهٔ خروجی ۵۱
نقطه‌ای و نرخ واکنش از عبارت ReactionRate یا قانون
جرم‌اثر پیش‌فرض و دوز بولوس و انفوزیون و رویداد
زمانی دقیق بر مرز شبکه است؛ این مرز در D1 تا D8 ثبت
است و هیچ عددی ساخته نشد. نام‌های نقطه‌دار
SimBiology.Model و SimBiology.Scenarios به BUILTINS
نمی‌رسند و ساخته نشدند و نام موجودی override نشد.
سیم‌کشی با glob خودکار ext_*.py در mr.py است؛ mr.py
دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۳۸ و ۱۷۳۸ و ۲۷۳۸) در برابر
مرجع مستقل ماتریس نمایی (scipy.linalg.expm روی
سامانهٔ خطی افزوده) در تست اجرا شد: در هر کیس زنجیرهٔ
خطی تصادفی دو تا چهار گونه با منبع null -> S1 و نرخ
خروج تصادفی هر گونه و مقدار نخستین تصادفی و StopTime
تصادفی از مجموعهٔ {۲، ۵، ۱۰، ۲۰} و دوز بولوس تصادفی
بر S1 و واریانت مقیاس‌دهندهٔ k1 و مشاهده‌پذیر مجموع
و اجرای گروهی دو واریانت و آمار آن و حالت ماندگار
تحلیلی k0/k_i و گزینش ستون total سنجیده شد و در هر
پانزده کیس برازش k1 با sbiofit از دادهٔ دقیق مرجع
بازیابی شد. نتیجه:
cases=270 elements=8960 mismatches=0
(پیش از ساخت هر ۳۰ نام غایب بود، پس ناهمخوانی ۸٬۹۶۰
به ۰ رسید). مثال‌های مستند گردش‌کار PK با واپاشی
نمایی دقیق و دوز schedule و repeat و انفوزیون و
واریانت و رویداد و واکنش برگشت‌پذیر و واکنش
دومولکولی در برابر RK4 مستقل تست و آمار گروهی و
بازیابی برازش و صدور و ورود و ذخیره و بارگذاری
پروژه و ویرایش StopTime روی عکس پیکربندی و ده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵
سبز و ۸ expectedFailure برای D1 تا D8. نگهبان گام
۷۳۴ نیز پس از این فایل سبز ماند (۱۳ تست،
ناهمخوانی ۰ از ۱۰٬۴۰۳).

## نام‌های افزوده (۳۰)

sbiomodel، sbioroot، addcompartment، addspecies،
addparameter، addreaction، addevent، addvariant،
adddose، addobservable، addconfigset، getvariant،
getdose، getconfigset، sbioselect، sbiovariant،
sbiodose، sbioconfigset، sbiosimulate،
sbiosteadystate، sbiofit، sbioensemblerun،
sbioensemblestats، sbioaccelerate، sbioexport،
sbioimport، sbioloadproject، sbiosaveproject،
addcontent، selectbyname.

## نام‌های ردشده (۱۲، بی‌سند/غلط‌حروف و پین‌شده در تست)

sbioModel و sbioSimulate و addSpecies و addReaction و
addCompartment و addParameter و sbioSelect و
sbioVariant و sbioDose و sbioConfigset و
sbioSteadystate و sbioFit؛ غیبتشان در تست نگهبان پین
شده است. نام‌های مستند ساخته‌نشده (addrule و
addkineticlaw و commit و createSimFunction و sbiodiff
و sbioplot و مانند آن‌ها) در مانده می‌مانند و در D1 و
D7 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: addrule و copyobj و delete نام‌های موجود
  جعبه‌ابزارهای دیگرند و ماژول fuzz حق override
  ندارد؛ پس قاعدهٔ مدل و کپی و حذف جزء با آن نام‌ها
  کار نمی‌کند و addkineticlaw مستند نیز ساخته نشد و
  قانون سینتیک فقط عبارت ReactionRate یا جرم‌اثر
  پیش‌فرض است.
- D2: مدل و جزءها و SimData struct‌اند نه کلاس‌های
  SimBiology.Model و مانند آن؛ class نام مستند را
  نمی‌دهد و نحو متدی کار نمی‌کند و sbioselect چندتایی
  سلول struct برمی‌گرداند نه آرایهٔ شیء و عکس مدل
  پس از افزودن جزء تازه نمی‌شود.
- D3: انتساب rx.ReactionRate پس از addreaction روی
  عکس لحظه‌ای می‌نشیند و به رجیستری نمی‌رسد؛ نرخ فقط
  با جفت نام-مقدار 'ReactionRate' هنگام addreaction
  ثبت می‌شود و بی آن جرم‌اثر پیش‌فرض با پارامتر k
  (اگر باشد) اعمال می‌شود.
- D4: حالت گونه مقدار (amount) است و ظرفیت محفظه
  غلظت نمی‌سازد و SolverType فقط ثبت می‌شود؛ خروجی
  شبکهٔ ثابت ۵۱ نقطه‌ای با RK4 است نه گام متغیر
  ode15s و حساسیت و تلرانس حل‌گر اثری ندارد.
- D5: sbioexport و sbioimport و sbiosaveproject و
  sbioloadproject فایل واقعی نمی‌نویسند و نمی‌خوانند
  (رجیستری درون‌حافظه‌ای، نه SBML و نه .sbproj) و
  sbiofit فقط یک پارامتر را با امضای ساده‌شده برازش
  می‌کند نه groupedData و estimatedInfo مستند و شکل
  آمار sbioensemblestats خلاصه است.
- D6: رویداد فقط یک بار در هر گذر از trigger و بر
  شبکهٔ زیرگام آتش می‌شود و یافتن ریشهٔ رویداد نیست؛
  ردیف خروجی در زمان دوز مقدار پس از دوز را نشان
  می‌دهد و واحد و تبدیل واحد گونه و پارامتر نیست.
- D7: تحلیل حساسیت و Sobol و اثرات ابتدایی و
  SimBiology.Scenarios نیستند و مشاهده‌پذیر فقط
  عبارت پس از شبیه‌سازی است و commit واریانت و
  createSimFunction و sbiodiff و sbioplot ساخته
  نشدند.
- D8 (مرز واقعی موتور): شبیه‌سازی تصادفی SSA و
  شتاب واقعی MEX در sbioaccelerate (فقط پرچم) و
  برنامهٔ گرافیکی و نمودار مدل و استقرار SimFunction
  و طراحی PKModelDesign نیست؛ هیچ‌یک شبیه‌سازی
  نشدند و صادقانه غایب‌اند.
