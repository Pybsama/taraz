# گام ۶۵۴ — هستهٔ محاسباتی Fuzzy Logic Toolbox، بخش دوم (لاین ۲)

## شاهد

نام‌های اصلی فازی پیش‌تر پوشش یافته بودند (گام‌های
۴۱۰ و ۴۱۳ و ۵۱۰ و ۵۱۳: mamfis و sugfis و addInput و
addMF و addRule و evalfis و توابع عضویت و defuzz و
getfis و setfis و showfis و plotmf و gensurf و evalmf
و anfis و genfis و readfis و writeFIS و
convertToType2 و fcm و subclust). در آغاز لاین شمار
builtinها ۵۱۵۵ بود و هر ۲۴ نام زیر پیش از ساخت، با
مفسر غایب راستی‌آزمایی شد؛ پس از ساخت ۵۱۷۹ است
(+۲۴). قراردادها از فهرست توابع Fuzzy Logic Toolbox
در MathWorks و صفحه‌های رسمی هر تابع خوانده شد:
probor با فرمول a+b−a*b، fuzarith با عملگرهای sum و
sub و prod و div بر برش آلفا، newfis با پیش‌فرض‌های
mamdani و min و max و min و max و centroid، genfis1
تقسیم شبکه‌ای با پیش‌فرض ۲ تابع gbellmf هر ورودی،
genfis2 خوشه‌بندی کاهشی با radii پیش‌فرض 0.5،
genfis3 خوشه‌بندی FCM با gaussmf، evalfisOptions با
NumSamplePoints پیش‌فرض 101 و پیام‌های warning،
gensurfOptions با NumGridPoints پیش‌فرض 15 و
tunefisOptions با Method پیش‌فرض ga و
OptimizationType پیش‌فرض tuning و DistanceMetric
پیش‌فرض rmse. نمایش FIS همان ساختار گام‌های پیشین
است و با evalfis موجود کار می‌کند؛ genfis1 و genfis2
و genfis3 بر genfis و genfisOptions موجود سوارند.
وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (654654 و 2718 و 42)، هر یک ۱۲ دور، در
برابر مرجع‌های مستقل در `test_fuzz654.py`: فرمول‌های
مستند توابع عضویت در پایتون خالص بازحساب شد (mf2mf:
مقدار تابع تبدیل‌شده در مرکز ۱ و در مرکز±نیم‌پهنای
نیم‌ارتفاع 0.5 و رفت‌وبرگشت مرکز و پهنا)، برش آلفای
مثلثی تحلیلی برای fuzarith در sum و sub (مثلث نتیجه
دقیقاً [a1+a2, b1+b2, c1+c2] و [a1−c2, b1−b2,
c1−a2]) و برش آلفای ریز ۵۰۰ سطحی مستقل برای prod،
probor در برابر a+b−a*b، شمار قاعدهٔ genfis1 برابر
حاصل‌ضرب numMFs و genfis3 برابر numClusters،
رفت‌وبرگشت convertToStruct و convertfis با برابری
خروجی evalfis، پیوند fistree از نام هم‌نام، و
tunefis با RMSE نهایی نامزدتر از آغازین. چون
fuzarith روی شبکهٔ x گسسته است، رواداری آن 0.05 و
شبکه 0.02 و پهنای اضلاع مثلث دست‌کم 0.6 گرفته شد؛
در اجرای نخست با شبکهٔ 0.05 و مثلث باریک، خطای
گسسته‌سازی تا 0.2 رسید و ۱۱۸ ناهمخوانی آمد که از
گسسته‌سازی بود، نه از فرمول، و با شبکهٔ ریزتر صفر
شد.

نتیجه: `cases=36 elements=55548 mismatches=0`. گارد:
۴ تست سبز و ۸ expectedFailure (D1 تا D8) و هر ۲۴
مثال راهنما اجرا شد.

مثال‌ها و پیش‌فرض‌های مستند پین‌شده: پیش‌فرض‌های
newfis و هر سه options و probor روی [0 0.5 1] و
[0.5 0.5 0.5] برابر [0.5 0.75 1] و genfis1 با ۲
قاعده و gbellmf و genfis3 با ۳ قاعدهٔ سوگنو.

## نام‌های افزوده (۲۴)

`mf2mf probor fuzarith newfis genfis1 genfis2 genfis3
evalfisOptions gensurfOptions tunefisOptions tunefis
getTunableSettings setTunable fistree convertToStruct
convertfis plotfis fuzzy mfedit ruleedit ruleview
surfview anfisedit findcluster`

tunefis جست‌وجوی الگوی مختصاتی قطعی روی پارامترهای
MF است و ماسک setTunable را می‌خواند؛ سقف ۴۰۰
ارزیابی و خلاصه با InitialRMSE و FinalRMSE برمی‌گردد.
fistree پیوندها را از خروجی و ورودی هم‌نام می‌سازد و
ورودی و خروجی بیرونی را جدا می‌کند. convertToStruct
ساختار قدیمی با فیلدهای name و type و andMethod و
input و output و rule می‌سازد و convertfis وارون
آن است.

## نام‌های ردشده (۱۲)

`removeRule getRule addTreeNode fuzzyVariable
evalfis2 chkfis fcmOptions subclustOptions
setTunableSettings convertToMamdani mamfis2 sugfis2`
— نام مستند نیستند و ساخته نشدند؛ در گارد پین
شده‌اند. (removeRule در فهرست رسمی توابع نیست؛ حذف
قاعده با نمایه‌گذاری روی Rules انجام می‌شود.)

## انحراف‌ها D1 تا D8

- D1: هفت راه‌انداز GUI یعنی fuzzy و mfedit و
  ruleedit و ruleview و surfview و anfisedit و
  findcluster پنجره باز نمی‌کنند؛ توصیف‌گر ساختاری
  با Name و Type='gui' و شمار ورودی و خروجی و قاعده
  برمی‌گردانند.
- D2: tunefis فقط جست‌وجوی الگوی مختصاتی است؛
  روش‌های مستند ga و particleswarm و anfis بازتولید
  نشده‌اند و گزینهٔ Method پذیرفته ولی به کار نمی‌رود
  (خلاصه همیشه Method='patternsearch' است). آموزش
  قاعده (OptimizationType='learning') نیز نیست.
- D3: mf2mf مرکز و نیم‌پهنای نیم‌ارتفاع را تطابق
  می‌دهد، نه جدول تبدیل دقیق MathWorks؛ نامتقارنی
  trimf و trapmf در تبدیل گم می‌شود و sigmf تبدیل
  نمی‌شود. تبدیل به gbellmf همیشه b=2 می‌گذارد.
- D4: evalfis درخت fistree را ارزیابی نمی‌کند و شکل
  Connections ساختار این پیاده‌سازی است، نه جدول
  مستند؛ اتصال صریح با ماتریس نیز پذیرفته نمی‌شود.
- D5: getTunableSettings ساختار برمی‌گرداند، نه
  شیءهای fuzzy.tuning.VariableSettings؛ شکل تنظیمات
  قاعده تقریبی است و تنظیم قاعده در tunefis اعمال
  نمی‌شود. کران‌های Minimum و Maximum ساختهٔ همین
  پیاده‌سازی‌اند.
- D6: genfis2 radii برداری (به ازای هر بعد) را
  نمی‌پذیرد و genfis3 فقط gaussmf می‌پذیرد؛
  xBounds و options قدیمی genfis2 نیز خوانده
  نمی‌شوند.
- D7: شکل فیلدهای ساختار قدیمی در convertToStruct و
  convertfis تقریبی است و عدم‌قطعیت نوع دوم
  (LowerScale و LowerLag) در تبدیل گم می‌شود.
- D8: plotfis توصیف‌گر ساختاری برمی‌گرداند، نه شکل؛
  و شیء evalfisOptions را evalfis موجود نمی‌خواند
  (فقط صورت نام-مقدار 'NumSamplePoints' کار می‌کند)
  و gensurfOptions را نیز gensurf نمی‌خواند.
