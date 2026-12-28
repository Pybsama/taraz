# گام ۶۵۰ — هستهٔ محاسباتی Database Toolbox (لاین ۲)

## شاهد

هستهٔ Database Toolbox پیش‌تر پوشش نیافته بود (در
`PHASES-fa.md` هیچ نشانی از آن نیست): در آغاز لاین شمار
builtinها ۵۱۳۰ بود و هر ۲۴ نام زیر پیش از ساخت، با مفسر
غایب راستی‌آزمایی شد؛ پس از ساخت ۵۱۵۴ است (+۲۴).
قراردادها از صفحه‌های رسمی MathWorks خوانده شد: فهرست
توابع Database Toolbox، صفحهٔ `sqlite` (حالت‌های
connect پیش‌فرض و readonly و create و ویژگی‌های
Database و IsOpen و IsReadOnly و AutoCommit با پیش‌فرض
'on')، `splitsqlquery` (SplitSize پیش‌فرض ۱۰۰۰۰۰ و
بازگشت کوئری اصلی اگر ردیف‌ها کمتر باشند)،
`executeSQLScript` (DataReturnFormat و ErrorHandling و
سقف ۲۵۰۰۰ نویسه)، `fetchmulti` (ساختار Data و
Metadata)، `sqlinnerjoin` (کلید مشترک خودکار و Keys و
MaxRows) و `databaseImportOptions` (SelectedVariableNames
و ExcludeDuplicates و RowFilter). موتور SQLite کتابخانهٔ
استاندارد پایتون است؛ اشیا ساختارند و نتیجهٔ خواندن
table است. وابستگی تازه‌ای افزوده نشد.

فاز: سه بذر (650650 و 2718 و 42)، هر یک ۲۵ دور، در
برابر مرجع‌های مستقل در `test_fuzz650.py`: ردیف‌های
مورد انتظار در پایتون خالص حساب شد و فایل پایگاه داده
پس از نوشتن با اتصال sqlite3 جداگانه‌ای که هیچ کدی با
پیاده‌سازی شریک نیست بازخوانده شد. هر دور: sqlwrite و
sqlread و fetch با WHERE و RowFilter و MaxRows و
گزینه‌های واردکردن (ستون گزیده و ExcludeDuplicates) و
datainsert و fastinsert و sqlupdate و هر دو join و
splitsqlquery (بازچینی صفحه‌ها با fetch) و sqlfind و
sqltableinfo و fetchmulti و exec و هر چهار
DataReturnFormat و executeSQLScript از فایل واقعی و
rollback و commit با AutoCommit خاموش.

نتیجه: `cases=75 elements=8222 mismatches=0`. گارد:
۴ تست سبز و ۸ expectedFailure (D1 تا D8) و هر ۲۴ مثال
راهنما اجرا شد. در مسیر ساخت دو نقص گرفته شد: مثال
راهنمای sqlupdate پرانتز سلولی دوتایی داشت و اصلاح شد؛
و در نخستین اجرای کامل فاز (۳۰ کیس و ۳۰۸۴ عنصر) ۳۰
ناهمخوانی آمد که هر ۳۰ از مرجع بود، نه پیاده‌سازی:
ارتفاع inner join ردیف‌های افزوده با کلید بی‌جفت (b=7)
و کلید NULL را نگه نمی‌دارد و مرجع آن‌ها را شمرده بود؛
مرجع با معنای SQL اصلاح شد و ناهمخوانی صفر شد.

مثال‌ها و پیش‌فرض‌های مستند پین‌شده: حالت‌های sqlite
(connect روی فایل نیست خطاست، create روی فایل هست
خطاست، readonly ویژگی IsReadOnly=1)، AutoCommit
پیش‌فرض 'on'، IsOpen=1، testConnection روی اتصال باز
۱، listDataSources تهی (منبع ثبت‌شده‌ای نیست)، و
بازگشت کوئری اصلی در splitsqlquery وقتی ردیف‌ها از
SplitSize کمترند.

## نام‌های افزوده (۲۴)

`sqlite isopen execute exec fetch fetchmulti sqlread
sqlwrite sqlupdate sqlfind datainsert fastinsert commit
rollback sqlinnerjoin sqlouterjoin rowfilter
databaseImportOptions databaseConnectionOptions
testConnection listDataSources splitsqlquery
executeSQLScript sqltableinfo`

اتصال ساختاری با ConnectionId است و حالت زنده در
رجیستری ماژول نگه داشته می‌شود؛ AutoCommit خاموش با
BEGIN تنبل و commit و rollback واقعی کار می‌کند.
sqlwrite جدول نیست را با نوع REAL و TEXT می‌سازد و
NaN را NULL می‌نویسد؛ خواندن NULL عددی NaN می‌دهد.
نام جدول و ستون فقط شناسهٔ معتبر می‌پذیرد و quote
می‌شود؛ مقدارها همیشه پارامتر بسته‌اند.

## نام‌های ردشده (۱۲)

`sqldelete sqlinsert sqlselect sqlcreate sqlquery
dbconnect sqlconnect sqlclose sqlcommit sqlrollback
sqltables sqlcolumns` — نام مستند نیستند و ساخته
نشدند؛ در گارد پین شده‌اند. (برای sqldelete سند
صریحاً می‌گوید چنین تابعی نیست و حذف با execute و
DELETE انجام می‌شود.)

## انحراف‌ها D1 تا D8

- D1: صورت عملگری مستند RowFilter یعنی `rf.a > 1`
  پشتیبانی نمی‌شود (ساختار عملگر ندارد)؛ صورت موجود
  `rowfilter('a','>',1)` یا نشاندن Column و Operator و
  Value روی ساختار است. همین حکم بر شرط‌های مرکب
  (AND و OR چندستونی) جاری است: فقط یک شرط.
- D2: `close(conn)` کار نمی‌کند؛ close از پیش builtin
  گرافیکی بود و override نشد، پس اتصال بسته‌شدنی نیست
  و isopen همیشه برای اتصال ساخته‌شده ۱ است.
- D3: اتصال JDBC و ODBC و MySQL و PostgreSQL نیست؛
  databaseConnectionOptions فقط ساختار گزینه می‌سازد و
  testConnection فقط برای sqlite و فایل هست ۱ می‌دهد.
  `database` و `odbc` و ORM (ormread و ormwrite و
  ormupdate) ساخته نشدند.
- D4: ستون متنی جدول خوانده‌شده cellstr است، نه string
  متلبی؛ نوع‌های datetime و categorical و logical در
  رفت‌وبرگشت حفظ نمی‌شوند (همه REAL و TEXT می‌شوند).
- D5: splitsqlquery صفحه‌ها را با LIMIT و OFFSET
  SQLite می‌سازد، نه نحو مستند OFFSET و FETCH NEXT؛ و
  برخلاف سند که رابط MATLAB به SQLite را پشتیبانی
  نمی‌کند، اینجا روی همان اتصال کار می‌کند.
- D6: runstoredprocedure ساخته نشد؛ SQLite رویهٔ
  ذخیره‌شده ندارد. همین حکم بر prepared statement و
  پارامترهای خروجی جاری است (execute پارامتر ورودی
  سلولی می‌پذیرد).
- D7: NULL متنی '' می‌شود، نه <missing>؛ و NULL در
  نخستین مقدار ستون (محدودیت مستند رابط SQLite)
  اینجا بی‌خطا خوانده می‌شود. شکل sqltableinfo و
  Metadata در fetchmulti و کرسر exec و ستون‌های
  listDataSources از سند راستی‌آزمایی نشد و پین
  نشده‌اند؛ :memory: نیز افزودهٔ این پیاده‌سازی است.
- D8: sqlupdate با data چندردیفی ردیف‌ها را پی‌درپی
  روی همهٔ ردیف‌های منطبق می‌نویسد (آخرین می‌ماند)،
  نه جفت‌به‌جفت با ردیف‌های منطبق. datainsert و
  fastinsert نیز جدول نیست را می‌سازند، حال آنکه سند
  آن‌ها را درج در جدول موجود می‌داند.
