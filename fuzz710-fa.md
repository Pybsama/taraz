# گام ۷۱۰ — ماندهٔ Control System Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نام «Control System» در PHASES-fa.md صفر بار آمده
است، اما هستهٔ آن از پیش ساخته شده بود: tf و ss و
zpk و pole و zero و damp و step و impulse و bode و
margin و rlocus و lqr و place و acker و ctrb و obsv و
gram و lyap و dlyap و care و dare و kalman و pid و
feedback و series و parallel و minreal و balreal و
modred و dcgain و bandwidth و getPeakGain و hinfnorm
و freqresp و evalfr و ssdata و tfdata و zpkdata و c2d
و d2c و append و blkdiag و connect و norm و lsim و
initial و nyquist و nichols و pzmap و sigma و stepinfo
و covar و estim و reg و augstate و canon و ctrbf و
obsvf و pidtune و pidstd و frd همگی در mr.BUILTINS
بودند. ماندهٔ محاسباتی مستندِ غایب، حل‌گرهای ضمنی و
تعمیم‌یافتهٔ ریکاتی و لیاپانوف، ساخت LQG، تأخیر کسری
و درونی، مدل‌های تعمیم‌یافته و بلوک‌های قابل تنظیم،
استخراج پاسخ نقطهٔ تحلیل و pid2 بود: هیچ‌یک از ۲۴ نام
زیر در mr.BUILTINS نبود و غیبت هر ۲۴ پیش از ساخت
راستی‌آزمایی شد (جمع کل هنگام نخستین بررسی ۵۵۹۶ بود
و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل
دقیقاً ۲۴ است). قراردادها از فهرست‌ها و صفحات رسمی
MathWorks Control System Toolbox خوانده شد: icare و
idare با [X,K,L,info] و پیش‌فرض‌های B=0 و R=I و S=0
و E=I و G=0 و گزینه‌های 'anti' و 'noscaling' و مثال
مستند icare با G=-B*B' و Q=C'*C و جواب منتشرشدهٔ
X با درایهٔ 15.3201؛ gcare و gdare با مداد همیلتونی و
سیمپلکتیک و report برابر ‎-1 و ‎-2 و 0 و صورت
'factor'؛ dlyapchol با X=R'*R و
A*X*A'-X+B*B'=0؛ lqgreg و lqgtrack با kest و k و
'1dof' و '2dof' و controls؛ thiran(tau,Ts) با
N=ceil(tau/Ts) و بخش کسری تمام‌گذر؛ delay2z و
hasInternalDelay و getDelayModel و setDelayModel با
[H,tau] و صورت یازده‌خروجی ماتریسی؛ genss و genmat و
realp و sumblk با sumblk('e = r - y') و signalsize و
گسترش برداری نام‌ها و جای‌نگهدار %؛
AnalysisPoint(name,N) با Location و Open و
tunableSS(name,Nx,Ny,Nu) و Astruct؛ getIOTransfer و
getLoopTransfer و getSensitivity و getPoints روی
genss؛ isstatic و pid2(Kp,Ki,Kd,Tf,b,c,Ts) با وزن‌های
نقطهٔ تنظیم b و c. مدل‌ها ساختارند و موتور LFT و
اتصال نام‌محور تازه نیست (مرز صریح D5 و D8).
وابستگی تازه‌ای افزوده نشد؛ حل‌گرها از SciPy موجودند.

فازینگ سه‌بذری (بذرهای ۷۱۰ و ۱۷۱۰ و ۲۷۱۰) در برابر
مرجع مستقل اجرا شد: icare و idare و gcare و gdare در
برابر solve_continuous_are و solve_discrete_are
SciPy و dlyapchol در برابر solve_discrete_lyapunov؛
thiran در برابر فرمول بستهٔ ضرایب تمام‌گذر؛ delay2z و
lqgreg و lqgtrack و pid2 و getIOTransfer و
getSensitivity و getLoopTransfer با ارزیابی تابع
تبدیل خروجی در نقطهٔ مختلط و مقایسه با حل معادلات
مستقیم و فرمول بسته؛ sumblk در برابر kron علامت‌ها؛
setDelayModel و getDelayModel با رفت‌وبرگشت tau و
ماتریس‌های H و بهرهٔ تأخیرصفر. نتیجه:
cases=360 elements=29308 mismatches=0
(پیش از ساخت هر ۲۴ نام غایب بود، پس ناهمخوانی
۲۹٬۳۰۸ به ۰ رسید). هر ۲۴ مثال راهنما و مثال‌های
مستند بالا و هشت خطای اعتبارسنجی نیز اجرا شد. تست
نگهبان ۱۳ تست دارد: ۵ سبز و ۸ expectedFailure برای
D1 تا D8.

## نام‌های افزوده (۲۴)

icare، idare، dlyapchol، gcare، gdare، lqgreg،
lqgtrack، thiran، delay2z، hasInternalDelay،
getDelayModel، setDelayModel، genss، genmat، realp،
sumblk، AnalysisPoint، tunableSS، getIOTransfer،
getLoopTransfer، getSensitivity، getPoints، isstatic،
pid2.

## نام‌های ردشده (۲۷، بی‌سند/غلط‌حروف و پین‌شده در تست)

analysisPoint و analysispoint و GENSS و genSS و
sumBlock و sumblock و realP و tunableSs و tunabless و
pidTwo و getIOtransfer و getLooptransfer و getpoints
و getsensitivity و isStatic و hasinternaldelay و
delay2Z و thiranFilter و lqgReg و lqgTrack و
dlyapChol و gCare و gDare و iCare و iDare و genMat و
analysisPoints (صورت حدسی یا غلط از نظر بزرگی و
کوچکی حروف؛ نام مستند AnalysisPoint با A بزرگ ساخته
شد و صورت‌های دیگر ساخته نشدند)؛ غیبتشان در تست
نگهبان پین شده است.

## انحراف‌ها D1 تا D8

- D1: icare و idare با E تکین (descriptor) پشتیبانی
  نمی‌شوند و info فقط Sx و Sr و Report دارد و
  U و V و W غایب‌اند و مقیاس همیشه ۱ است؛ 'anti' در
  idare وارون‌پذیری A بسته را می‌خواهد.
- D2: صورت 'factor' در gcare و gdare عامل بدیهی
  D=I و X1=I می‌دهد، نه مقیاس‌بندی متلب؛ مسیر
  report برابر ‎-2 و جواب نامتناهی با متلب زنده
  وریفای نشده است.
- D3: lqgreg و lqgtrack فرض می‌کنند نخستین nx خروجی
  kest برآورد حالت است و در '1dof' اندازه‌گیری
  تخمین‌گر y=-e گرفته می‌شود؛ تمایز تخمین‌گر جاری و
  تأخیری گسسته تشخیص داده نمی‌شود.
- D4: thiran فقط مرتبهٔ ceil(tau/Ts) را می‌سازد؛
  delay2z تأخیرها را ثانیه و مضرب صحیح Ts می‌گیرد و
  صورت FRD و ioDelay ماتریسی و تأخیر درونی صفر در
  میان تأخیرها پشتیبانی نمی‌شود.
- D5 (مرز واقعی موتور): genss و genmat و realp و
  tunableSS و AnalysisPoint ساختارند؛ حساب LFT و
  جهش Blocks و یکپارچگی systune در کار نیست و
  مقادیر آغازین tunableSS وریفای نشده است.
- D6: getIOTransfer و getSensitivity فقط گزینش
  کانال نام‌دارند و getLoopTransfer از وارون S
  کانال نقطه ساخته می‌شود؛ بازکردن حلقهٔ نقطهٔ دیگر
  و استخراج از مدل داخلی genss واقعی بازحساب
  نمی‌شود و D تکین S خطاست.
- D7: pid2 با Tf=0 و Kd ناصفر نامناسب است و فقط
  صورت چندجمله‌ای کانال‌ها را دارد، بی‌تحقق فضای
  حالت؛ فرمول گسسته ForwardEuler ثابت است و تبدیل
  pid2(sys) پشتیبانی نمی‌شود.
- D8: connect موجود sumblk و AnalysisPoint را
  مصرف نمی‌کند و اتصال نام‌محور بازسازی نشد؛
  getPoints فقط فیلدهای AnalysisPoints و Blocks
  همین ساختارها را می‌خواند و شکل نام‌ها برای SISO
  رشته است، نه سلول.
