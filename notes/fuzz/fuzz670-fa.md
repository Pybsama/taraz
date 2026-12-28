# گام ۶۷۰ — هستهٔ سیمولینک: ویرایش برنامه‌ای مدل (لاین ۲)

## شاهد

نامزدها پیش از انتخاب سنجیده شدند: Wavelet فقط ۱ نام مستند
غایب داشت، Curve Fitting پانزده، Global Optimization دو،
Robotics سیزده و Vehicle و UAV هر یک شش؛ هستهٔ سیمولینک ۴۱
نام غایب داشت و برداشته شد. در آغاز لاین شمار builtinها ۵۲۶۴
بود و هر ۲۵ نام زیر پیش از ساخت با مفسر غایب راستی‌آزمایی شد
(در FUNCTIONS-en.md نیز نبودند)؛ افزودهٔ این فایل دقیقاً ۲۵
است (پس از ساخت ۵۲۸۹؛ لاین‌های موازی جمع را جابه‌جا می‌کنند).
قراردادها از صفحهٔ رسمی Programmatic Model Editing و صفحهٔ هر
نام در MathWorks خوانده شد
(https://au.mathworks.com/help/simulink/programmatic-modeling.html):
simulink صفحهٔ آغاز و start_simulink بی‌پنجره آغاز می‌کند و
isSimulinkStarted از R2020b هست؛ load_system مدل را در حافظه
می‌نشاند و handle برمی‌گرداند و bdIsLoaded پس از آن ۱ است
(https://nl.mathworks.com/help/simulink/slref/load_system.html)؛
open_system مدل و کتابخانه و زیرسیستم و دیالوگ بلاک را باز
می‌کند و صورت loadonly معادل load_system است و modeهای
window و tab و mask و force و parameter و OpenFcn مستند است
(https://au.mathworks.com/help/simulink/slref/open_system.html)؛
save_system و save_system(sys) و save_system(sys,newSys) نام
فایل برمی‌گرداند و bdIsDirty پس از ذخیره ۰ است
(https://au.mathworks.com/help/simulink/slref/save_system.html)؛
bdclose و bdclose(sys) و bdclose('all') بی‌ذخیره می‌بندد
(https://au.mathworks.com/help/simulink/slref/bdclose.html)؛
bdroot مدل سطح‌بالای سیستم جاری یا عناصر داده‌شده است و gcs
مسیر سیستم جاری و gcb مسیر بلاک جاری و gcbh handle آن است و
بارگذاری دوم مدل آن را سیستم جاری نمی‌کند و بستن مدل جاری
مدل پیشین را جاری می‌کند
(https://au.mathworks.com/help/simulink/slref/bdroot.html و
https://au.mathworks.com/help/simulink/slref/gcs.html و
https://au.mathworks.com/help/simulink/slref/gcb.html)؛
getfullname(handle) مسیر بلاک یا خط و
getSimulinkBlockHandle(path) handle یا ‎-1 است
(https://au.mathworks.com/help/simulink/slref/getfullname.html و
https://au.mathworks.com/help/simulink/slref/getsimulinkblockhandle.html)؛
find_system و find_system(Model) و
find_system(Model,Name=Value) با Type و BlockType و Name و
SearchDepth و FindAll و Regexp و CaseSensitive جست‌وجو می‌کند
و با handle ورودی یا FindAll=on handle برمی‌گرداند
(https://au.mathworks.com/help/simulink/slref/find_system.html)؛
delete_block بلاک‌ها را با مسیر یا handle حذف می‌کند
(https://au.mathworks.com/help/simulink/slref/delete_block.html)
و delete_line(sys,'src/port','dst/port') خط را؛
add_param(sys,param=val) پارامتر مدل می‌افزاید و با get_param
خوانده می‌شود و delete_param فقط پارامتر افزوده‌شده را حذف
می‌کند
(https://se.mathworks.com/help/simulink/slref/add_param.html)؛
hilite_system برجسته می‌کند و 'none' برمی‌دارد؛ addterms برای
درگاه‌های بی‌اتصال Terminator و Ground می‌نشاند و به خط‌های
بی‌اتصال کاری ندارد
(https://au.mathworks.com/help/simulink/slref/addterms.html)؛
replace_block(sys,current,new,'noprompt') بلاک‌های هم‌نوع را
بی‌پرسش جایگزین می‌کند و مسیرهای جایگزین‌شده را برمی‌گرداند
(https://au.mathworks.com/help/simulink/slref/replace_block.html).
مدل‌ها همان رجیستری new_system و add_block و add_line گام ۶۶۵
هستند تا نام‌های تازه روی مدل ساخته‌شده با آن‌ها کار کنند.
وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (670670 و 2718 و 42)، هر یک ۱۲ دور، در برابر
مرجع مستقل گراف در `test_fuzz670.py`: مدل تصادفی با ۳ تا ۱۰
بلاک از هشت نوع SimEvents و خط‌های تصادفی ساخته شد و
find_system با همهٔ فیلترها و رفت‌وبرگشت handle و مسیر و
add_param و delete_param و save و bdIsDirty و open و gcb و
replace_block و delete_line و شمار درگاه‌های بی‌اتصال
addterms و delete_block و bdclose در پایتون خالص بازحساب شد.

نتیجه: `cases=36 elements=2742 mismatches=0`. گارد: ۴ تست
سبز و ۷ expectedFailure (D1 تا D7) و هر ۲۵ مثال راهنما اجرا
شد.

## نام‌های افزوده (۲۵)

`simulink start_simulink isSimulinkStarted load_system
open_system save_system bdclose bdroot gcs gcb gcbh
getfullname getSimulinkBlockHandle find_system delete_block
delete_line add_param delete_param hilite_system bdIsLoaded
bdIsDirty bdIsLibrary bdIsSubsystem addterms replace_block`

## نام‌های ردشده (۱۲)

`bdRoot GCS GCB findSystem loadSystem openSystem saveSystem
deleteBlock deleteLine addParam bdIsloaded hiliteSystem`
— نام مستند نیستند (صورت درستشان حروف کوچک/بزرگ دیگری دارد) و
ساخته نشدند؛ در گارد پین شده‌اند.

## انحراف‌ها D1 تا D8

- D1: بارگذاری از فایل نیست: load_system و open_system فقط
  مدل از پیش ساخته‌شده با new_system را می‌پذیرند و مدل روی
  مسیر متلب یا کتابخانهٔ simulink از فایل .slx و .mdl خوانده
  نمی‌شود.
- D2: پنجرهٔ گرافیکی نیست: simulink و start_simulink و
  open_system و hilite_system پنجره و دیالوگی باز نمی‌کنند و
  برخلاف سند (بی‌خروجی) ساختار یا شمار برمی‌گردانند؛
  bdclose و delete_block و delete_line و add_param و
  delete_param و addterms نیز شمار برمی‌گردانند.
- D3: save_system فایلی نمی‌نویسد؛ نام فایل برگشتی و پاک‌شدن
  bdIsDirty درست است اما پس از bdclose بارگذاری دوباره از
  همان نام ممکن نیست و گزینه‌های Name=Value ذخیره نیست.
- D4: سلسله‌مراتب نیست: زیرسیستم و کتابخانه ساخته نمی‌شود،
  bdIsLibrary و bdIsSubsystem برای مدل‌های موجود همیشه ۰
  است، مسیر تودرتوی model/sub/block حل نمی‌شود و
  getfullname روی handle خط خطا می‌دهد.
- D5: زیرمجموعهٔ API پارامتر و جست‌وجو: set_param روی پارامتر
  افزوده‌شده با add_param کار نمی‌کند (get_param کار می‌کند)
  و قیدهای find_system چون SearchUnderMasks و
  SearchInsideLibraryLinks و FollowLinks و MatchFilter
  نیستند و خطا می‌دهند.
- D6: ردیابی سیستم و بلاک جاری ناقص است: فقط load_system و
  open_system و hilite_system آن را می‌نشانند؛ new_system و
  add_block سیستم جاری را عوض نمی‌کنند و
  set_param(0,'CurrentSystem',...) نیست.
- D7: replace_block فقط هشت نوع بلاک SimEvents و Terminator
  و Ground را جایگزین می‌کند و بی 'noprompt' خطا می‌دهد
  (دیالوگ انتخاب نیست) و صورت پارامتر-مقدار آن نیست؛
  addterms نیز مدل درگاه حدسی دارد (هر بلاک یک درگاه ورودی و
  یک خروجی جز EntityGenerator بی‌ورودی و EntityTerminator
  بی‌خروجی).
- D8: صادقانه: رجیستری مدل از closure توابع گام ۶۶۵ خوانده
  می‌شود و اگر نباشد رجیستری جدا به کار می‌رود؛ bdIsDirty
  فقط تغییرهای نام‌های این فایل را می‌بیند (add_block و
  set_param آن را آلوده نمی‌کنند) و روی مدل بارگذاری‌نشده
  خطا می‌دهد (حدس)؛ خروجی‌های منطقی عددی‌اند نه logical؛
  gcbh بی‌بلاک جاری ‎-1 و gcs و gcb بی‌مدل جاری رشتهٔ تهی
  است (حدس)؛ نام بلاک‌های addterms (Terminator و
  Terminator1 و مانندشان) حدس است؛ مجموعهٔ پیکربندی
  (getActiveConfigSet و مانندشان) و موتور شبیه‌سازی
  سیمولینک فراتر از موتور رویداد گسستهٔ گام ۶۶۵ نیست.
