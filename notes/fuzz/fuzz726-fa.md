# گام ۷۲۶ — هستهٔ Parallel Computing Toolbox (لاین ۲)

## شاهد و گزینش جعبه‌ابزار

نامزدها با grep در PHASES-fa.md سنجیده شدند: Powertrain
Blockset و Parallel Computing Toolbox و OPC Toolbox و
ThingSpeak صفر اشاره داشتند و Video یک اشاره. نامزد نخست،
Powertrain Blockset، در سند رسمی MathWorks تقریباً سراسر
بلوک‌های Simulink (Drivetrain و Propulsion و Transmission
و مانند آن‌ها) و اپ Virtual Vehicle Composer است و بیست
نام سادهٔ مستند تازه نمی‌داد؛ ساختن قرارداد برای بلوک‌ها
عددسازی بود، پس صادقانه رد شد. نامزد دوم، Parallel
Computing Toolbox، بیش از بیست نام سادهٔ مستند غایب داد و
برگزیده شد؛ به Video و OPC Toolbox و ThingSpeak نوبت
نرسید. غیبت هر ۵۵ نام زیر پیش از ساخت در برابر
mr.BUILTINS راستی‌آزمایی شد (جمع کل هنگام بررسی ۵۷۱۴ بود
و با لاین‌های موازی در حرکت است؛ افزودهٔ این فایل دقیقاً
۵۵ است). قرارداد هر نام از صفحه‌های رسمی MathWorks
Parallel Computing Toolbox خوانده شد: parpool با
poolsize و بازه و ویژگی‌های Connected و NumWorkers و
AttachedFiles و IdleTimeout و SpmdEnabled و gcp با
'nocreate' و الگوی مستند poolsize، parcluster با
Profile و NumWorkers، parfeval با اجرای سریال بی‌استخر
مستند و State و fetchOutputs و fetchNext با شاخص و
afterEach و afterAll، batch با مثال مستند sqrt از
[64 100] و createJob و createCommunicatingJob و
createTask (سلولِ سلول چند وظیفه) و submit و
fetchOutputs با خطای کار ناتمام، distributed و
codistributed و codistributor1d با Dimension و Partition
و مثال مستند [1,2,3,4] و redistribute، خانوادهٔ spmd و
نام‌های کهنهٔ lab و gcat و gop و gplus که سند رسمی
بازنام‌گذاری‌شان به spmdCat و spmdReduce و spmdPlus را
ثبت کرده و spmdReduce روی یک کارگر که مستند خود آرایه
است، ticBytes و tocBytes، parforOptions با MaxNumWorkers
و RangePartitionMethod و SubrangeSize، و getCurrentTask و
getCurrentJob و getCurrentCluster که روی کلاینت double
خالی مستند می‌دهند. اجرا سریال است و کارگر واقعی نیست؛
این مرز در D1 تا D8 ثبت است و هیچ عددی ساخته نشد.
نام‌های نقطه‌دار parallel.* به BUILTINS نمی‌رسند و ساخته
نشدند. سیم‌کشی با glob خودکار ext_*.py در mr.py است؛
mr.py دست نخورد و وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۲۶ و ۱۷۲۶ و ۲۷۲۶) در برابر مرجع
مستقل پایتون خالص در تست اجرا شد: در هر کیس شمار کارگر و
بردار و دو اسکالر تصادفی ساخته شد و خروجی parpool و gcp و
parfeval و parfevalOnAll و fetchNext و afterEach و
afterAll و batch و کار چندوظیفه‌ای و distributed و
codistributed و شش تابع spmd و g و پخش و صندوق پیام و
tocBytes و parforOptions و فایل‌های چسبیده با مرجع
سنجیده شد. نتیجه:
cases=270 elements=16399 mismatches=0
(پیش از ساخت هر ۵۵ نام غایب بود، پس ناهمخوانی ۱۶٬۳۹۹ به
۰ رسید). مثال‌های مستند gcp و batch و createJob و
codistributor1d و fetchNext و getCurrent* و چهارده خطای
اعتبارسنجی نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز و
۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۵۵)

parpool، gcp، parcluster، parfeval، parfevalOnAll،
fetchOutputs، fetchNext، cancel، afterEach، afterAll،
batch، createJob، createCommunicatingJob، createTask،
submit، distributed، codistributed، codistributor1d،
isdistributed، iscodistributed، redistribute، spmdIndex،
spmdSize، spmdBarrier، spmdBroadcast، spmdSend،
spmdReceive، spmdProbe، spmdSendReceive، spmdReduce،
spmdCat، spmdPlus، labindex، numlabs، labBarrier،
labBroadcast، labSend، labReceive، labProbe،
labSendReceive، gcat، gop، gplus، ticBytes، tocBytes،
parforOptions، canUseGPU، gputimeit،
listAutoAttachedFiles، addAttachedFiles،
updateAttachedFiles، deleteAttachedFiles، getCurrentTask،
getCurrentJob، getCurrentCluster.

## نام‌های ردشده (۲۵، بی‌سند/غلط‌حروف و پین‌شده در تست)

parPool و Parfeval و fetchOutput و fetchnext و aftereach
و createjob و submitJob و distributedArray و
codistributedArray و codistributor و isDistributed و
spmdindex و spmdsize و labIndex و numLabs و gCat و
ticbytes و parforoptions و canUseGpu و gpuTimeit و
getcurrenttask و parallelPool و workerCount و futureState
و jobState؛ غیبتشان در تست نگهبان پین شده است. نام‌های
مستند ساخته‌نشده (codistributor2dbc و Composite و
getCodistributor و findJob و findTask و demote و promote
و recreate و cancelAll و saveProfile و مانند آن‌ها) در
مانده می‌مانند و در D3 و D8 ثبت‌اند.

## انحراف‌ها D1 تا D8

- D1: کارگر واقعی نیست؛ parpool فقط شمار خواسته‌شده را
  ثبت می‌کند و اجرا سریال است، parpool تازه استخر پیشین
  را بی‌خطا جایگزین می‌کند و NumWorkers پیش‌فرض از شمار
  CPU منطقی ماشین است نه هستهٔ فیزیکی مستند.
- D2: استخر و Future و کار و خوشه struct‌اند نه
  parallel.Pool و parallel.Future و parallel.Job؛ class
  نام مستند را نمی‌دهد، delete(pool) و delete(job) کار
  نمی‌کند و نحو متدی p.addAttachedFiles نیست.
- D3: distributed و codistributed پوشش struct با فیلدهای
  DistributedKind و Data و GlobalSize‌اند (نام فیلدها از
  سند نیست)؛ حساب و اندیس‌گذاری و gather روی آن‌ها کار
  نمی‌کند و codistributor2dbc و Composite و
  getCodistributor ساخته نشدند.
- D4: بلوک کلیدواژه‌ای spmd نیست (حلقهٔ parfor در موتور
  هست)؛ توابع spmd روی کلاینت با یک کارگر و صندوق پیام
  خودی معنا دارند، حال آنکه سند labSend و labReceive را
  با numlabs بزرگ‌تر از ۱ می‌خواهد.
- D5: Future هم‌زمان است و بی‌درنگ finished یا failed
  می‌شود؛ حالت queued و running دیده نمی‌شود، cancel روی
  Future تمام‌شده بی‌اثر است و pause در parfeval کلاینت
  را می‌بندد.
- D6: structها عکس لحظه‌ای‌اند و State و Tasks و Read پس
  از submit و fetchNext در نسخهٔ دست کاربر کهنه می‌مانند؛
  حالت زنده در رجیستری با ID است و submit و cancel برخلاف
  سند خروجی برمی‌گردانند.
- D7: اشیای نقطه‌دار parallel.pool.DataQueue و
  parallel.pool.Constant و parallel.Pool و
  parallel.Future نیستند؛ نام تخت معادلشان مستند نیست و
  ساخته نشد.
- D8 (مرز واقعی موتور): فقط پروفایل‌های Processes و
  Threads و local هست و زمان‌بند و انبار کار پایدار نیست،
  صورت اسکریپتی batch ساخته نشد، listAutoAttachedFiles
  تحلیل خودکار ندارد و همیشه خالی است، شکل tocBytes
  (ماتریس صفر کارگر در ۲) از سند قطعی وریفای نشد،
  پیش‌فرض‌های parforOptions خالی‌اند، gputimeit زمان CPU
  است و canUseGPU همیشه false است چون GPU واقعی نیست.
