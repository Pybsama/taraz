# گام ۶۹۸ — هستهٔ ROS Toolbox (لاین ۲)

## شاهد

در PHASES-fa.md عبارت ROS Toolbox صفر بار آمده است.
در آغاز لاین شمار builtinها ۵۴۹۳ بود و نام‌های ros* فقط
rosser و rosenbrock23 بودند؛ غیبت هر ۲۴ نام زیر پیش از
ساخت در برابر mr.BUILTINS راستی‌آزمایی شد و افزودهٔ این
فایل دقیقاً ۲۴ است و پس از ساخت شمار کل ۵۵۱۷ شد
(لاین‌های موازی جمع کل را جابه‌جا می‌کنند). قراردادها از
صفحات رسمی MathWorks خوانده شد: rosinit مستر و گرهٔ
سراسری می‌سازد و rosshutdown قطع می‌کند و
rospublisher(topic,type) و rossubscriber(topic[,type])
با BufferSize پیش‌فرض ۱ و rosmessage(type|pub) و
send(pub,msg) و receive(sub) است
(https://se.mathworks.com/help/releases/R2022b/ros/ug/
exchange-data-with-ros-publishers-and-subscribers.html)؛
rosparam با list/get/set/delete و درخت پارامتر است
(https://www.mathworks.com/help/releases/r2026a/ros/ref/
rosparam.html)؛ rosactionserver از R2022a و
rosactionclient و rossvcclient/rossvcserver و rosservice
و rosrate و rostf در فهرست رسمی ROS Network Access in
MATLAB آمده‌اند
(https://es.mathworks.com/help/ros/referencelist.html)؛
rosdevice اتصال به دستگاه دوردست ROS است
(https://au.mathworks.com/help/ros/ros-in-simulink.html).
هستهٔ واقعی: رجیستری حالت شبکه (گرهٔ سراسری، ناشر،
مشترک، سرور و مشتری سرویس، سرور و مشتری اکشن)،
اعتبارسنجی نام تاپیک و سرویس و اکشن و پارامتر و نوع
پیام (کاتالوگ ۱۴ نوع استاندارد) و آرگومان‌ها و جفت‌های
نام-مقدار، صف پیام مشترک با BufferSize و آخرین پیام از
rostopic echo، پیام تحلیلی قطعی شبیه‌سازی‌شده به‌جای
شبکهٔ ROS واقعی (مرز صریح D3: عنصر j پیام k تاپیک t،
صفرمبنا، mod((k+1)(j+2)+sum(ord(t)),97)/10) و پاسخ
سرویس شبیه‌سازی‌شده Data+1 و زمان شبیه‌سازی قطعی که فقط
waitfor(rosrate) پیش می‌برد. شیء ساختار با RosId است
(D1)؛ receive از پیش معنای باس CAN دارد و dispatch
ROS روی آن نیست (D2). وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۶۹۸ و ۱۶۹۸ و ۲۶۹۸) در برابر مرجع
مستقل تحلیلی پایتون خالص اجرا شد: نوع پیام و طول payload
و شمار ارسال و BufferSize و نرخ و تیک و پارامتر و درخواست
سرویس تصادفی، آخرین پیام echo و شمار پیام تاپیک و
پارامتر و زمان شبیه‌سازی و پاسخ سرویس و پیام تحلیلی
تاپیک بی‌ناشر همگی در برابر مرجع. نتیجه:
cases=360 elements=6013 mismatches=0 (از نخستین اجرا؛
ناسازگاری پیشین صفر بود). هر ۲۴ مثال راهنما و مثال‌های
مستند (BufferSize پیش‌فرض ۱، نرمال‌سازی نام تاپیک،
ارسال و echo پیام String، پیام تحلیلی تاپیک بی‌ناشر،
پارامتر و has، تبدیل پاسخ سرویس، دسترس‌پذیری اکشن،
زمان و مدت، rosmsg show و list با ۱۴ نوع و یازده خطای
اعتبارسنجی) نیز اجرا شد. تست نگهبان ۱۳ تست دارد: ۵ سبز
و ۸ expectedFailure برای D1 تا D8.

## نام‌های افزوده (۲۴)

rosinit، rosshutdown، rospublisher، rossubscriber،
send، rosmessage، rosmsg، rostopic، rosnode، rosparam،
rossvcserver، rossvcclient، call، rosservice،
rosactionserver، rosactionclient، rosrate، waitfor،
rostime، rosduration، rosbag، rosdevice، rosgenmsg،
rostf.

## نام‌های ردشده (۲۰، بی‌سند/نامطمئن و پین‌شده در تست)

rosbuild و rosmatlabgen و rosreadmessage و rosbagreader
و rosbagwriter و rossimulink (نامطمئن؛ سند رسمی برایشان
در دست نبود و نام حدسی ساخته نشد) و roscore و roslaunch
و rosrun (ابزار خط فرمان ROS، نه تابع MATLAB) و
صورت‌های غلط از نظر بزرگی/کوچکی حروف: rosInit،
rosShutdown، rosPublisher، rosSubscriber، rosMsg،
rosMessage، rosSvcClient، rosTopic، rosParam، rosNode،
rosBag؛ غیبتشان در تست نگهبان پین شده است. receive و
readMessages و select و isvalid و delete و pause و
reset از پیش در BUILTINS بودند (معنای دیگر) و در فهرست
ردشده نیستند.

## انحراف‌ها D1 تا D8

- D1: شیء ساختار است (RosId و فیلدهای ویژگی)، نه handle؛
  حالت در رجیستری می‌ماند. فقط BufferSize مشترک از فیلد
  ساختار به رجیستری همگام می‌شود؛ LatestSeq و NumQueued
  و IsServerAvailable و NumSubscribers عکس لحظهٔ ساخت‌اند
  و زنده به‌روز نمی‌شوند.
- D2: نام‌های مشترک receive (باس CAN) و readMessages و
  select و isvalid و delete و pause و reset از پیش معنای
  دیگری دارند و dispatch ROS روی آن‌ها نیست؛ دریافت
  مسدودکننده و latestmessage و sendgoal و cancelgoal و
  waitForServer و getparam و setparam ساخته نشدند و صف
  پیام فقط با rostopic echo (آخرین پیام) خوانده می‌شود و
  مصرف نمی‌شود. اصلاحش کار لاین سازگاری است.
- D3: شبکه و سخت‌افزار واقعی نیست: پیام تاپیک بی‌ناشر
  تحلیلی قطعی است (mod((k+1)(j+2)+sum(ord(t)),97)/10)،
  پاسخ سرویس تبدیل ثابت Data+1 است و callback سرور صدا
  زده نمی‌شود، rosdevice وصل نمی‌شود (IsConnected صفر)،
  rostf سه قاب ثابت می‌دهد، rosbag از نام فایل شبیه‌سازی
  می‌شود و rosnode فقط گرهٔ سراسری را می‌شناسد و rosinit
  به هر hostای می‌پذیرد.
- D4: صورت خروجی با MATLAB فرق دارد: پیام ساختار تخت با
  Data برداری/متنی و MessageType و Seq و Stamp است نه
  فیلدهای تودرتوی واقعی (Twist.Linear.X و مانند آن)،
  فقط ۱۴ نوع پیام کاتالوگ شناخته می‌شود، send و
  rosshutdown و rosparam set/delete مقدار عددی
  برمی‌گردانند، rostopic echo ساختار پیام می‌دهد نه چاپ،
  rosmsg show ساختار ساده است و rostime و rosduration
  ساختار Sec/Nsec/Total‌اند نه شیء زمان.
- D5: هم‌زمان و بی‌callback است: echo تاپیک بی‌ناشر
  پیام تحلیلی تولید می‌کند و منتظر نمی‌ماند، rosinit
  دوباره بی‌خطا همان گره را می‌دهد، NewMessageFcn صدا
  زده نمی‌شود، waitfor زمان شبیه‌سازی را بی‌درنگ پیش
  می‌برد و انتظار دیواری ندارد و rostopic hz/bw از زمان
  شبیه‌سازی با کف یک ثانیه حساب می‌شود.
- D6: زیرمجموعهٔ واسط‌هاست: نام‌های ROS 2 (ros2node و
  ros2publisher و مانند آن) و rosaction و بلوک‌های
  Simulink و تولید کد و استقرار گره (runNode و stopNode
  و مانند آن) نیست، rosgenmsg فایل پیامی نمی‌خواند و
  نمی‌سازد و نوع سفارشی پس از آن هم ناشناخته می‌ماند و
  اجرای هدف اکشن مدل نشده و فقط ثبت و دسترس‌پذیری سرور
  اکشن هست.
- D7: سقف‌های شبیه‌سازی: مقدار پارامتر فقط عددی یا متنی
  است (سلول و ساختار نه)، rosbag دو تاپیک ثابت /chatter
  و /scan و شمار پیام از فرمول نام فایل می‌دهد، گذرواژهٔ
  rosdevice نادیده گرفته و ذخیره نمی‌شود، پوشهٔ
  rosgenmsg وارسی نمی‌شود، تبدیل tf جست‌وجو نمی‌شود و
  ساعت /clock مدل نشده است.
- D8 (مرز واقعی موتور): متد نقطه‌ای شیء (pub.send و
  sub.receive) و نام‌های کلاسی ros.Node و ros.Publisher
  به BUILTINS نمی‌رسند، رویداد و delete شیء مدل نشده و
  رجیستری تا rosshutdown رشد می‌کند و rosshutdown همهٔ
  موجودیت‌ها و تاپیک‌ها و پارامترها را پاک می‌کند.
