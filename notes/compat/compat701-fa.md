# گام ۷۰۱ — سازگاری ROS Toolbox (لاین ۱)

## شاهد

نقص‌های D1 تا D8 گام ۶۹۸ (fuzz698-fa.md) در
ext_compat701.py رسیدگی شد: ۴۰ override و ۲۸ نام
تازهٔ مستند؛ mr.py دست نخورد و ثبت با glob خودکار
ext_compat*.py پس از ext_fuzz698 است. غیبت هر ۲۸ نام
تازه پیش از ساخت در برابر mr.BUILTINS راستی‌آزمایی
شد (جمع کل آن لحظه ۵۵۱۷ و افزودهٔ این لاین دقیقاً
۲۸ است؛ با لاین موازی گام ۷۰۲ جمع کل هنگام گزارش
۵۵۶۹ بود). نام‌های latestmessage و getparam و
setparam و ros2serviceclient و ros2serviceserver و
sendgoal و cancelgoal و waitforserver و runNode و
stopNode در صفحات رسمی زیر سند نداشتند و ساخته
نشدند و در تست پین‌اند. هر override درون هستهٔ ۶۹۸
را از closure می‌خواند تا سبد فازینگ ۶۹۸ صفر بماند.
قراردادها از صفحات رسمی MathWorks خوانده شد:
rossubscriber با LatestMessage و NewMessageFcn و
BufferSize و receive
(https://www.mathworks.com/help/releases/r2026a/ros/ref/subscriber.html)؛
sendGoal و cancelGoal و cancelAllGoals و
sendGoalAndWait و waitForServer و rosaction
(https://es.mathworks.com/help/ros/referencelist.html?type=function&category=ros-in-matlab&s_tid=CRUX_topnav)؛
ParameterTree با get و set و has و search و del
(https://www.mathworks.com/help/releases/r2026a/ros/ref/parametertree.html)؛
call و isServerAvailable سرویس
(https://www.mathworks.com/help/releases/r2026a/ros/ref/serviceclient.call.html)؛
rosbagreader و select و readMessages
(https://ch.mathworks.com/help/releases/R2026b/ros/ref/rosbagreader.html)؛
getTransform و canTransform و waitForTransform و
sendTransform و transform
(https://ch.mathworks.com/help/ros/ros-network-connection-and-exploration.html)؛
نام‌های ROS 2
(https://www.mathworks.com/help/ros/ros2-in-matlab.html?s_tid=CRUX_lftnav)؛
rosShowDetails
(https://ch.mathworks.com/help/ros/ug/work-with-basic-ros-messages.html).
حدس‌های برچسب‌خورده: زنجیرهٔ قاب tf
(/map به /odom با [1 0 0] و /odom به /base_link با
[0 1 0])، طول payload پیام درخواست و هدف (۱)،
ترتیب payload در Odometry، شمار پیام bag از فرمول
نام فایل و تبدیل شبیه‌سازی‌شدهٔ Data+1 برای سرویس و
اکشن بی‌callback. وابستگی تازه‌ای افزوده نشد.

فازینگ سه‌بذری (بذرهای ۷۰۱ و ۱۷۰۱ و ۲۷۰۱) در برابر
مرجع مستقل تحلیلی پایتون خالص اجرا شد: نوع پیام و
طول payload و شمار ارسال و BufferSize و نرخ و تیک
و هدف اکشن تصادفی، LatestMessage و شمار صف و
پیام‌های receive به ترتیب صف و زمان شبیه‌سازی و
نتیجهٔ اکشن همگی در برابر مرجع. نتیجه:
cases=360 elements=5363 mismatches=0. سبد فازینگ
۶۹۸ نیز دوباره اجرا شد: cases=360 elements=6013
mismatches=0. تست نگهبان test_compat701.py نوزده
تست دارد: ۱۱ سبز و ۸ expectedFailure (یک سنجاق
برای هر نقص). در test_fuzz698.py سنجاق‌های D2 و D3
و D4 و D7 برداشته شد چون آن قراردادها اکنون
می‌گذرند و سنجاق غیبت rosbagreader نیز برداشته شد
چون از R2021b مستند است؛ سنجاق‌های D1 و D5 و D6 و
D8 ماند و آن فایل ۱۳ تست با ۴ expectedFailure سبز
است. رگرسیون همسایه نیز سبز ماند: test_compat697
نوزده تست با ۸ expectedFailure و fuzz697
mismatches=0. هر سه فایل روی هم ۵۱ تست با ۲۰
expectedFailure سبزند.

## نام‌های تازه (۲۸)

has، search، del، isServerAvailable، sendGoal،
sendGoalAndWait، cancelGoal، cancelAllGoals،
waitForServer، rosaction، canTransform،
waitForTransform، sendTransform، transform،
rosbagreader، ros2node، ros2publisher،
ros2subscriber، ros2message، ros2svcclient،
ros2svcserver، ros2actionclient، ros2actionserver،
ros2param، ros2rate، ros2genmsg، ros2bagreader،
rosShowDetails.

## سرنوشت D1 تا D8

- D1 نیمه‌بسته: انتساب ویژگی با قلاب
  _HANDLE_STRUCT_ASSIGN_HOOK (زنجیرهٔ PREV گام ۶۹۷
  حفظ شد) اعتبارسنجی و به رجیستری همگام می‌شود و
  عکس تازه برمی‌گردد؛ ویژگی خواندنی‌تنها و ناشناخته
  خطاست. get و set مقدار زنده می‌دهند و class و
  isa و isvalid و isobject و properties و methods و
  fieldnames روی شیء کار می‌کنند و رجیستری مرجع است
  (عکس کهنه BufferSize را برنمی‌گرداند). ماندهٔ
  سنجاق: خواندن مستقیم sub.LatestSeq عکس لحظه‌ای
  است، چون قلاب خواندن فیلد در موتور نیست.
- D2 نیمه‌بسته: receive و readMessages و select و
  getTransform و showdetails و get و set و class و
  isa و isvalid و isobject و properties و methods و
  fieldnames و delete و reset روی شیء ROS dispatch
  می‌شوند و روی ورودی دیگر معنای پیشین را دارند
  (شاهد: select ابر نقطه و پروتکل videoinput گام
  ۶۹۷ سبز). سنجاق D2 گام ۶۹۸ برداشته شد. ماندهٔ
  سنجاق: متد نقطه‌ای sub.receive به BUILTINS
  نمی‌رسد.
- D3 نیمه‌بسته: شبکه و سخت‌افزار واقعی نیست و
  ساختگی ادعا نمی‌شود: میدان
  Transport='simulated-analytic' در هر عکس آشکار
  است و rosinit نشانی IPv4 نامعتبر
  (256.256.256.256) را رد می‌کند و rosinit دوم با
  مستر دیگر خطاست و callback سرور سرویس و
  ExecuteGoalFcn اکشن و NewMessageFcn مشترک واقعاً
  صدا زده می‌شوند و rosdevice وصل نمی‌شود
  (IsConnected صفر). سنجاق D3 گام ۶۹۸ برداشته شد.
  ماندهٔ سنجاق: rosinit به host معتبر ولی
  دسترس‌ناپذیر در شبیه‌سازی پذیرفته می‌شود.
- D4 نیمه‌بسته: پیام فیلدهای تودرتوی واقعی دارد
  (Twist.Linear.X و Pose.Position و Orientation و
  LaserScan.Ranges و Header برای نوع‌های
  سربرگ‌دار) و با Data همگام است و rosmsg show
  فیلد و Definition می‌دهد و rosShowDetails متن
  خلاصه برمی‌گرداند و rostime و rosduration با
  عملگر + و - و مقایسه کار می‌کنند و خروجی دوم
  rossvcclient و rosactionclient پیام درخواست و
  هدف است. سنجاق D4 گام ۶۹۸ برداشته شد. ماندهٔ
  سنجاق: rostime ساختار است نه شیء ros.Time و
  send مقدار عددی برمی‌گرداند و میدان RosSync برای
  همگام‌سازی در پیام هست.
- D5 نیمه‌بسته: receive صف را مصرف می‌کند و روی صف
  تهی خطای timeout می‌دهد (چندخروجی status و متن
  می‌دهد) و callbackها هنگام send صدا زده می‌شوند
  و هدف اکشن تا sendGoalAndWait فعال می‌ماند و
  cancelGoal و cancelAllGoals آن را لغو می‌کنند.
  ماندهٔ سنجاق: rostopic echo تاپیک بی‌ناشر برای
  سبد فازینگ ۶۹۸ همچنان پیام تحلیلی می‌سازد و
  انتظار دیواری نیست.
- D6 نیمه‌بسته: نام‌های ROS 2 (ros2node و
  ros2publisher و ros2subscriber و ros2message و
  ros2svcclient و ros2svcserver و ros2actionclient
  و ros2actionserver و ros2param و ros2rate و
  ros2genmsg و ros2bagreader) و rosaction و
  sendGoal و cancelGoal و waitForServer و
  isServerAvailable و has و search و del و
  canTransform و waitForTransform و sendTransform و
  transform و rosbagreader و rosShowDetails افزوده
  شد و rosgenmsg و ros2genmsg پوشهٔ واقعی را
  می‌خواند و نوع سفارشی از فایل .msg ثبت می‌شود
  (با rosshutdown پاک می‌شود) و اجرای هدف اکشن
  مدل شد. ماندهٔ سنجاق: ros2('topic','list') و
  بلوک Simulink و استقرار گره و تولید کد نیست.
- D7 نیمه‌بسته: مقدار پارامتر سلول و ساختار هم
  می‌پذیرد و rosparam delete فضای نام را پاک
  می‌کند و rosbag و rosbagreader و ros2bagreader
  فایل یا پوشهٔ نبوده و سربرگ غیر rosbag را رد
  می‌کند و select با Topic و Time و MessageType و
  readMessages پیام‌های گزینش را می‌دهد و تبدیل tf
  روی گراف قاب‌ها حساب می‌شود و گذرواژهٔ rosdevice
  ذخیره نمی‌شود. سنجاق D7 گام ۶۹۸ برداشته شد.
  ماندهٔ سنجاق: شمار پیام bag از فرمول نام فایل
  است نه تجزیهٔ باینری واقعی و ساعت /clock مدل
  نشده است.
- D8 نیمه‌بسته: delete شیء را از رجیستری برمی‌دارد
  و tombstone می‌گذارد و isvalid پس از آن نادرست
  است و کار با شیء حذف‌شده خطاست و rosshutdown
  همه را tombstone و پاک می‌کند. ماندهٔ سنجاق:
  متد نقطه‌ای pub.send و نام کلاسی ros.Publisher
  مرز موتور است.
