# گام ۳۳۴ — فازینگ هندسهٔ محاسباتی (Lane 2)

## شاهد و روش

`fuzz334_scratch.py` با سه بذر 334334 و 2718 و 42، شمارش
عنصری، در برابر مرجع‌های مستقل `scipy.spatial` و
`scipy.spatial.distance` و فرمول‌های بسته و قرارداد مستند
MathWorks. شکل نادرست یا خطا، همهٔ عنصرهای مرجع را ناهمخوان
می‌شمارد؛ ورودی نامعتبر یک عنصر است و باید `EvalError` بدهد،
نه خطای خام پایتون و نه نام تعریف‌نشده.

قراردادهای نامطمئن نقص شمرده نشدند: ترتیب مثلث و وجه و سلول
مجموعه است و پیش از سنجش مرتب شد، رأس آغازین حلقهٔ پوسته و
polyshape آزاد است، `alphaSpectrum` فقط ویژگی‌محور آزموده شد
(مرتب بودن و دربرگرفتن هر شعاع محیطی دلونی) چون MathWorks
روشن نمی‌کند نیم‌طول یال‌ها نیز فهرست می‌شوند یا نه، رأس‌های
کمان `polybuffer` با فرمول مساحت اشتاینر و تلرانس
گسسته‌سازی سنجیده شدند، و `interpm` با ویژگی طول قطعه و
سرهای خط.

## موجودی

هستهٔ خانواده از پیش موجود بود: `delaunay` و `delaunayn` و
`delaunayTriangulation` و `voronoi` و `voronoin` و
`convhull` و `convhulln` و `polyshape` و `nsidedpoly` و
`inpolygon` و `polyarea` و `pdist` و `pdist2` و `squareform`
و `dsearchn` و `tsearchn` و `pointLocation` و `circumcenter`
و `incenter` و `freeBoundary` و `boundary` و `polyxpoly` و
`rectint` و `area` و `perimeter` و `centroid` و `isinterior`
و `holes` و `numregions` و `numboundaries` و `numsides` و
`rotate` و `scale` و `translate` و `polyintersect` و
`polyunion` و `griddata` و `scatteredInterpolant`.
`polybool` و `polyclip` نبودند؛ `polybool` نام مستند
Mapping است و ساخته شد، `polyclip` نام مستند MathWorks
نیست و ساخته نشد.

بیست‌وپنج نام مستندِ نبوده در `ext_fuzz334.py` ساخته شد:
`triangulation` (جسم با `Points` و `ConnectivityList`،
سطح سه‌بعدی با اتصال سه‌ستونی نیز) و `alphaShape` (با
`Alpha` و `HoleThreshold` و `RegionThreshold`؛ بی آلفا
کوچک‌ترین آلفای تک‌ناحیه‌ای) و روش‌هایشان
`barycentricToCartesian` و `cartesianToBarycentric` و
`edgeAttachments` و `vertexAttachments` و `edges` و
`featureEdges` و `faceNormal` و `vertexNormal` و
`isInterior` و `boundaryFacets` و `convexHull` و
`criticalAlpha` و `alphaSpectrum` و `nearestNeighbor`، و
روش‌های polyshape یعنی `subtract` (با سوراخ و ناحیهٔ جدا،
موتور بولی ترتیبی روی مرزها) و `overlaps`، و نام‌های
Mapping یعنی `polybool` و `polybuffer` و `poly2ccw` و
`poly2cw` و `ispolycw` و `reducem` و `interpm`.

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz334` | 35674 | 7168 |
| پس از آن | 35674 | 1399 |
| دلتا | — | 5769 |

دلتا دقیقاً عنصرهای بخش‌های بیست‌وپنج نام تازه است؛ هیچ بخش
پیشین بدتر نشد (شمار عنصر هر بخش پیش و پس یکسان وریفای شد).
شمار توابع داخلی از 2917 به 2942 رسید. از 60 بخش، 51 بخش
پاک است و 9 بخش ناهمخوانی دارد که همه زیر D1 تا D9
می‌نشینند.

بخش‌های پاک، از جمله: `delaunay` دوبعدی و سه‌بعدی و
`delaunayn` تا چهاربعدی در برابر scipy، `voronoin` با سطر
`Inf` و سلول‌ها، `convhull` دوبعدی (حلقهٔ بستهٔ پادساعتگرد
و مساحت) و سه‌بعدی (وجه و حجم) و `convhulln` دوبعدی و
چهاربعدی، polyshape با سوراخ و چندناحیه و ساده‌سازی پاپیون
و `nsidedpoly` و چرخش و مقیاس و انتقال حول مرکز هندسی،
`inpolygon` با نقطهٔ روی مرز و سوراخ NaN و قاعدهٔ زوج‌وفرد،
`polyarea` سطری و ماتریسی و وارونه، هر ده فاصلهٔ `pdist` و
`pdist2` با `'Smallest'` و `squareform` دوسویه، `dsearchn`
و `tsearchn` و `circumcenter` و `incenter` و `freeBoundary`
در صورت ماتریسی، `boundary` نقطه‌ها با هر سه ضریب انقباض،
`polyxpoly` و `rectint`، و هر 24 ورودی نامعتبر (8 هسته و
6 نام تازه، هر یک در سه بذر).

## نقص‌های ماندهٔ هسته

### D1 — جسم delaunayTriangulation نیست (189 عنصر)

```matlab
DT=delaunayTriangulation([0 0;1 0;0 1;1 1]); x=DT.Points
% خطای دسترسی فیلدی؛ DT ماتریس اتصال است، نه جسم
DT=delaunayTriangulation([0 0;1 0;0 1;1 1],[1 2;2 4])
% خطا؛ صورت قیددار مستند است
```

خروجی کنونی `[T, info]` اختراعی است؛ قرارداد مستند جسم با
`Points` و `ConnectivityList` و `Constraints` است و روش‌ها
(`nearestNeighbor` و `pointLocation` و `isInterior` و
`convexHull` و `voronoiDiagram`) روی آن می‌نشینند.
اشاره به هماهنگ‌کننده: `delaunayTriangulation` همان ساختار
`triangulation` گام ۳۳۴ را برگرداند (به‌علاوهٔ `Constraints`)
تا روش‌های تازه بی‌تغییر روی آن کار کنند؛ صورت `[T, info]`
کنونی با مستند ناسازگار است و باید یا برداشته شود یا پشت
قرارداد جسم پنهان گردد.

### D2 — یال‌های نامتناهی voronoi حذف می‌شوند (578 عنصر)

```matlab
[vx,vy]=voronoi([0 1 0 1],[0 0 1 1]); size(vx,2)   % 0؛ مستند 4
```

هر یال نامحدود در مستند یک سر `Inf` دارد و هر ستون `vx` و
`vy` یک یال است؛ پیاده‌سازی کنونی فقط یال‌های متناهی را
می‌دهد (راهنمایش نیز همین را می‌گوید) و روی چهار نقطهٔ
مربع خروجی تهی است. `voronoin` درست است و همان داده را
دارد.
اشاره: ستون هر یال `ridge` از `voronoin` ساخته شود و سر
نامحدود `Inf` بگیرد.

### D3 — روش‌های بولی polyshape روی نام‌های عام نمی‌نشینند (60 عنصر)

```matlab
a=polyshape([0 2 2 0],[0 0 2 2]); b=polyshape([1 3 3 1],[1 1 3 3]);
c=intersect(a,b)   % خطا؛ مستند مساحت 1
d=union(a,b)       % خطا؛ مستند مساحت 7
f=xor(a,b)         % خطا؛ مستند مساحت 6
g=buffer(a,0.5)    % خطا؛ مستند مساحت 4+2+pi/4
```

`subtract` و `overlaps` در گام ۳۳۴ ساخته شدند و درست‌اند،
اما `intersect` و `union` و `xor` و `buffer` نام‌های عام
هسته‌اند و polyshape را نمی‌شناسند؛ `polyintersect` و
`polyunion` داخلی درست کار می‌کنند.
اشاره: در هر چهار نام، وقتی هر دو ورودی polyshape است به
موتور بولی برود (موتور `ext_fuzz334` هر چهار عمل را دارد)؛
`buffer(pg,d)` همان `polybuffer` است.

### D4 — صورت جسمی روش‌های موجود triangulation نیست (48 عنصر)

```matlab
TR=triangulation([1 2 3;2 4 3],[0 0;1 0;0 1;1 1]);
F=freeBoundary(TR)        % خطا؛ فقط freeBoundary(P,T)
nb=neighbors(TR,1)        % خطا؛ neighbors گرافی است
[C,R]=circumcenter(TR)    % صورت جسمی مستند نیست
[ti,b]=pointLocation(TR,[0.25 0.25])   % صورت جسمی مستند نیست
```

اشاره: هر چهار نام وقتی ورودی نخست ساختار دارای `Points` و
`ConnectivityList` است به مسیر جسمی بروند؛ `neighbors(TR,ID)`
همسایهٔ روبه‌روی هر رأس است و مرز `NaN` می‌گیرد.

### D5 — pointLocation بیرونی 0 می‌دهد، نه NaN (266 عنصر)

```matlab
[ti,b]=pointLocation([0 0;2 0;0 2],[1 2 3],[3 3])
% ti=0؛ مستند NaN (bary درست NaN است)
```

`tsearchn` همان قرارداد را درست با `NaN` اجرا می‌کند.
اشاره: شاخص بیرونی `NaN` شود تا کد کاربر با `isnan` غربال
کند، نه با مقایسه با صفر.

### D6 — گزینهٔ Simplify در convhull نیست (3 عنصر)

```matlab
k=convhull([0 1 1 0 0.5],[0 0 1 1 0],'Simplify',true)   % خطا
```

اشاره: جفت نام-مقدار `'Simplify'` پذیرفته شود؛ با `true`
نقطه‌های هم‌خط روی یال پوسته حذف می‌شوند.

### D7 — شکل خروجی isinterior حفظ نمی‌شود (216 عنصر)

```matlab
pg=polyshape([0 1 1 0],[0 0 1 1]);
[inn,onn]=isinterior(pg,[0.5 2],[0.5 0.5]); size(inn)   % [2 1]؛ مستند [1 2]
```

مقدارها درست‌اند و فقط شکل ستونی می‌شود؛ `inpolygon` شکل
را درست حفظ می‌کند.
اشاره: خروجی هم‌شکل `x` پرسش باشد.

### D8 — تابع فاصلهٔ سفارشی pdist نیست (9 عنصر)

```matlab
d=pdist([0 0;3 4;6 0],@(a,b) abs(a(1)-b(1))+abs(a(2)-b(2)))
% خطا؛ مستند [7 6 7]
```

اشاره: دستگیرهٔ تابع با امضای `distfun(XI,XJ)` پذیرفته
شود؛ `pdist2` نیز همین صورت را دارد.

### D9 — area و perimeter روی alphaShape نمی‌نشینند (30 عنصر)

```matlab
shp=alphaShape([0 0;1 0;0 1;1 1],inf); a=area(shp)   % خطا؛ مستند 1
p=perimeter(shp)                                     % خطا؛ مستند 4
```

جسم `alphaShape` از گام ۳۳۴ هست اما `area` و `perimeter`
عام هسته ساختار آن را نمی‌شناسند. مساحت دقیق شکل آلفا با
کمان‌های مرزی است، نه فقط اجتماع مثلث‌های دلونی؛ در
`alpha=inf` هر دو بر پوستهٔ محدب یکی‌اند.
اشاره: در `area` و `perimeter` ساختار دارای `Points` و
`Alpha` شناخته شود و مساحت با تصحیح قطعهٔ دایره‌ای هر یال
مرزی حساب گردد.

## قراردادهای نامطمئنِ کنارگذاشته

پیاده نشدند و در شمار نیامدند: مساحت و محیط دقیق کمان‌دار
شکل آلفا در آلفای متناهی (زیر D9)، فهرست دقیق
`alphaSpectrum` (نیم‌طول یال‌ها)، قرارداد `criticalAlpha`
در آلفای لبه‌ای نقطهٔ تنها، جهت و بسته‌بودن خروجی
`polybool` در Mapping (خروجی این گام حلقهٔ بسته است)،
`HoleThreshold` و `RegionThreshold` فراتر از ذخیرهٔ مقدار،
روش‌های نمایش (`triplot` و `trimesh` و `trisurf` و
`tetramesh` و `plot` روی polyshape و alphaShape)،
`delaunayTriangulation` قیددار و `isConstrained` و
`edgeAttachments` روی آن (زیر D1)، `polyshape` با
`'SolidBoundaryOrientation'` فراتر از پذیرش کنونی، و
فاصلهٔ `spearman` و `correlation` روی سطر ثابت.

## آزمون‌ها

`test_fuzz334.py`: 18 آزمون، 9 سبز و 9
`expectedFailure` برای D1 تا D9، بی‌موفقیت نامنتظره.
