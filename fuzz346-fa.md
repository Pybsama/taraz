# گام ۳۴۶ — فازینگ آمار چندمتغیره و خوشه‌بندی (Lane 2)

## شاهد و روش

`fuzz346_scratch.py` با سه بذر 346346 و 2718 و 42، شمارش عنصری،
در برابر `scipy.cluster` و `scipy.spatial` و `scipy.stats` و
فرمول‌های بسته و قرارداد مستند MathWorks. کمیت‌های علامت‌نامتغیر
(pca و canoncorr) با قدر مطلق و برچسب خوشه‌ها به‌صورت افراز
(ماتریس هم‌عضویتی) سنجیده شدند؛ شکل نادرست یا خطا در فراخوانی
معتبر همهٔ عنصرهای مرجع را ناهمخوان می‌شمارد و ورودی ساختاری
نامعتبر یک عنصر است و باید `EvalError` بدهد.

سه اصلاح مرجع در راه ثبت شد و ادعای نادرست کنار رفت: پیوندهای
scipy صفرمبنا و متلب یک‌مبناست و ارتفاع‌ها از ستون سوم خوانده
می‌شوند؛ `manova1` بردار p ترتیبی (ویلكس با تقریب کای‌دو بارتلت)
برمی‌گرداند نه اسکالر، و تراز در آن دقیق بود؛ `factoran` در
متریک کوواریانس است نه همبستگی (بارها در واحد اصلی‌اند و
`lambda*lambda'` با کوواریانس نمونه می‌خواند) و ردّ آن به‌سبب
درجهٔ آزادی منفی در p=2 و m=1 با قرارداد مستند سازگار است.
همچنین مرکز آغازین صفر در kmeans با فاصلهٔ cosine نامعتبر است
و مرجع اصلاح شد؛ و `inconsistent([1 2 3])` و `mdscale` با
بردار فاصلهٔ سه‌عنصری فراخوانی معتبرند، نه ورودی نامعتبر.

## موجودی و نام‌های تازه

از نام‌های مستند خانواده، pca و pcacov و pcares و factoran و
rotatefactors و canoncorr و manova1 و clusterdata و linkage و
cluster و dendrogram و cophenet و kmeans و kmedoids و
silhouette و fitgmdist و mahal و cmdscale و procrustes و
dbscan و spectralcluster و tsne و knnsearch و pdist و pdist2 و
squareform و mvnpdf و mvncdf و mvnrnd و hotellingt2 موجود
بودند. نه نام به‌کلی نبود و در `ext_fuzz346.py` ساخته شد:
`ppca` و `barttest` و `inconsistent` و `optimalleaforder` و
`mdscale` و `gmdistribution` و `evalclusters` و `rangesearch`
و `createns`. شمار توابع داخلی از 2986 به 2995 رسید.

قراردادهای نام‌های تازه: ppca با `[coeff,score,pcvar,mu,v,S]`
(pcvar مقدارهای ویژهٔ کوواریانس، v میانگین مقدارهای ویژهٔ
کنارگذاشته، S با W و Recon و RMSResid و nloglk؛ NaN دادهٔ
گمشده و برآورد EM)؛ barttest با `[ndim,p,chisq]` و آمارهٔ
بارتلت `-[n-1-d-(2q^2+q+2)/(6q)] log Vk` و درجهٔ آزادی
`(q+2)(q-1)/2`؛ inconsistent با معنای scipy و عمق پیش‌فرض 2؛
optimalleaforder با برنامه‌ریزی پویای دقیق روی چرخش
زیر‌درخت‌ها (تا 60 برگ)؛ mdscale نامتری SMACOF با رگرسیون
هم‌تن و معیارهای stress و sstress و metricstress و
metricsstress؛ gmdistribution با sigma کامل p-by-p-by-k و
قطری p-by-1-by-k و مشترک p-by-p و شرط معین مثبت؛
evalclusters با معیارهای CalinskiHarabasz و DaviesBouldin و
silhouette و gap و خوشه‌بندی kmeans و linkage و
gmdistribution؛ rangesearch و createns با سلول‌های idx و dist
مرتب بر حسب فاصله.

ماندهٔ صادقانه: شیء gmdistribution در تراز ساختار است و
همراهان pdfGMM و posteriorGMM و clusterGMM فقط مدل fitgmdist
را می‌پذیرند؛ فرمول دقیق barttest از ادبیات بارتلت
(Bentler و Yuan) گرفته شد، نه از متن MathWorks که در دسترس
نبود.

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz346` | 64460 | 8627 |
| پس از آن | 64460 | 7203 |
| دلتا | — | 1424 |

دلتا دقیقاً عنصرهای بخش‌های نه نام تازه است؛ هیچ بخش پیشین
بدتر نشد. 7203 ناهمخوانی مانده همه زیر D1 تا D8 است.

بخش‌های پاک، از جمله: pca کامل (coeff و score و latent و
tsquared و explained و mu و NumComponents و Centered و
Algorithm) و pcacov و pcares و canoncorr با آمار wilks و
manova1 دو و سه گروهی و factoran (کران psi و کوواریانس
ضمنی) و هر هفت روش linkage در ارتفاع و جفت‌های ادغام و
cophenet و cluster با MaxClust و Cutoff و clusterdata و
kmeans با Start قطعی در سه فاصلهٔ sqeuclidean و cityblock و
cosine (idx و C و sumd و D) و kmedoids و silhouette با خوشهٔ
تک‌عضوی و mahal و مقادیر ویژهٔ cmdscale و procrustes پایه و
fitgmdist (بازیابی مرکزها و NLL و AIC و BIC) و هر 16 ورودی
ساختاری نامعتبر در سه بذر با EvalError.

## نقص‌های ماندهٔ هسته

ماژول ext_fuzz نمی‌تواند نام موجود را override کند، پس هر هشت
نقص در نگهبان `expectedFailure` است.

### D1 — صورت Criterion در cluster نیست (6075 عنصر)

```matlab
x=cluster(linkage([0;1;3;6]),'Cutoff',2,'Criterion','distance')
```

### D2 — ستون‌های Y در cmdscale (405 عنصر)

مستند است Y ماتریس n-by-p با p شمار مقدارهای ویژهٔ مثبت است؛
تراز n-by-n با ستون‌های صفر برمی‌گرداند.

```matlab
[a,b]=cmdscale(pdist([0 0;1 0;0 1;1 1;2 2]))  % size(a) باید [5 2] باشد
```

### D3 — dendrogram: دسته‌ها و آرگومان p نیست (138 عنصر)

H در تراز درخت متنی است نه دستهٔ خطوط، و `dendrogram(Z,0)`
(همهٔ برگ‌ها) خطاست. T و P جایگشت درست‌اند.

### D4 — صورت Xtype در factoran نیست (12 عنصر)

```matlab
[a,b]=factoran(cov(X),1,'Xtype','covariance','Nobs',60)
```

### D5 — صورت SharedCovariance در fitgmdist نیست (3 عنصر)

```matlab
x=fitgmdist(X,3,'SharedCovariance',true)
```

### D6 — گزینه‌های VariableWeights و Rows در pca نیست (24 عنصر)

```matlab
[a,b,c]=pca(X,'VariableWeights',[1 2])
[a,b,c]=pca(X,'Rows','complete')   % و 'pairwise'
```

### D7 — گزینه‌های procrustes و خروجی transform نیست (411 عنصر)

```matlab
[d,Z,tr]=procrustes(X,Y,'Reflection',false)  % و 'Scaling',false
```

### D8 — آرگومان فاصله در silhouette نیست (135 عنصر)

```matlab
s=silhouette(X,idx,'cityblock')
```

## آزمون‌ها

`test_fuzz346.py`: ۱۲ آزمون، ۴ سبز و ۸ `expectedFailure`
سنجاق‌شده بر D1 تا D8.

## یادداشت ادغام برای هماهنگ‌کننده

تست هستهٔ DOCS-fa.md ایجاب می‌کند هر تابع داخلی در فهرست
DOCS باشد؛ نه نام تازه (`ppca` و `barttest` و `inconsistent`
و `optimalleaforder` و `mdscale` و `gmdistribution` و
`evalclusters` و `createns` و `rangesearch`) هنوز در آن
فهرست نیست و افزودنشان با هماهنگ‌کننده است. این لاین
DOCS-fa.md را دست نزد.
