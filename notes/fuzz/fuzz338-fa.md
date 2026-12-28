# گام ۳۳۸ — فازینگ خانوادهٔ گراف، گذر دوم (Lane 2)

## شاهد و روش

خانوادهٔ گراف در گام ۲۵۴ فاز شده بود (۳۰ نام ساخته شد) و متن و
رشته در گام ۲۸۶؛ از این رو این گذر نام‌ها و صورت‌های مستندِ
پوشش‌نیافتهٔ گراف را می‌سنجد، نه تکرار گام ۲۵۴ را.
`fuzz338_scratch.py` با سه بذر 338338 و 2718 و 42، شمارش
عنصری، در برابر `scipy.sparse.csgraph` (دایکسترا و بلمن–فورد و
مؤلفه‌ها و MST و بیشینهٔ جریان) و بروت‌فورس (همهٔ مسیرها و
شمار چرخه‌ها) و قرارداد مستند MathWorks. شکل نادرست یا خطا،
همهٔ عنصرهای مرجع را ناهمخوان می‌شمارد؛ ورودی نامعتبر یک عنصر
است و باید `EvalError` بدهد، نه خطای خام پایتون و نه نام
تعریف‌نشده.

قراردادهای نامطمئن نقص شمرده نشدند: مرکزیت closeness روی گراف
گسسته (فرمول MathWorks برای فاصلهٔ Inf روشن نیست؛ فقط گراف
همبند سنجیده شد و پاک بود)، بردار گره در `neighbors` و
`successors` و `predecessors`، شکل جدول رویدادهای
`bfsearch`/`dfsearch` (فقط وجود صورت پرچمی سنجیده شد، زیر D5)،
و روش‌های نمایشی `labelnode` و `highlight` و `layout` که
ساخته نشدند.

## موجودی

هستهٔ خانواده از گام ۲۵۴ موجود بود: `graph` و `digraph` و
`distances` و `degree` و `indegree` و `outdegree` و
`neighbors` و `successors` و `predecessors` و `bfsearch` و
`dfsearch` و `numnodes` و `numedges` و `adjacency` و
`incidence` و `laplacian` و `subgraph` و `condensation` و
`nearest` و `allpaths` و `addedge` و `rmedge` و `addnode` و
`rmnode` و `findedge` و `inedges` و `outedges` و `mincut` و
`cyclebasis` و `isisomorphic`، به‌علاوهٔ `centrality` و
`conncomp` و `minspantree` و `maxflow` و `shortestpath` و
`toposort` و `isdag` و خویشانشان. جسم گراف و نام گره در تراز
نیست؛ قرارداد خانواده ماتریس مجاورت است.

شش نام مستندِ نبوده در `ext_fuzz338.py` ساخته شد:
`findnode` (شمارهٔ موجود، نبوده 0) و `ismultigraph` (در
قرارداد مجاورتی همیشه false) و `reordernodes` (جایگشت گره‌ها)
و `flipedge` (برگرداندن جهت یال) و `simplify` (برداشتن
خودحلقه، با `'keepselfloops'`) و `shortestpathtree`
(درخت و فاصله‌ها و مسیرها، با `'Method'` چهارگانه).

## شمار پیش و پس

| | عنصر | ناهمخوانی |
|---|---|---|
| پیش از `ext_fuzz338` | 94085 | 37444 |
| پس از آن | 94085 | 21519 |
| دلتا | — | 15925 |

دلتا دقیقاً عنصرهای بخش‌های شش نام تازه و ورودی‌های نامعتبر
آنهاست؛ هیچ بخش پیشین بدتر نشد (شمار عنصر هر بخش پیش و پس
یکسان وریفای شد). شمار توابع داخلی از 2942 به 2948 رسید. از
76 بخش، 49 بخش پاک است و 27 بخش ناهمخوانی دارد که همه زیر
D1 تا D13 می‌نشینند.

بخش‌های پاک، از جمله: `distances` جهت‌دار و بی‌وزن و منفیِ
DAG در برابر scipy، `degree` با خودحلقه (دو شمرده می‌شود) و
`indegree` و `outdegree` و `adjacency` هر دو صورت و
`laplacian`، همسایه و جانشین و پیشین، مجموعهٔ دسترس‌پذیر
`bfsearch` و `dfsearch` و یکنواختی سطح BFS، افراز
`conncomp` ضعیف و قوی، closeness همبند، مجموع `minspantree`
و مقدار `maxflow` و `mincut` در برابر scipy، اعتبار
`toposort` و `isdag` هر دو سو، `nearest` و شمار `allpaths`
بروت‌فورس و شمار `cyclebasis`، سازنده‌های `graph`/`digraph`
و `addedge` و `rmedge(s,t)` و `addnode` و `rmnode` و
`subgraph` شماره‌ای و `isisomorphic` هر دو سو، هر شش نام
تازه، و هر 18 ورودی نامعتبر در سه بذر.

## نقص‌های ماندهٔ هسته

### D1 — centrality: گونه و گزینه و خودحلقه (3885 عنصر)

```matlab
x=centrality([1 1 0;1 0 1;0 1 0],'degree')   % [1;2;1]؛ مستند [3;2;1]
x=centrality([0 1;0 0],'indegree')            % خطا؛ گونهٔ مستند است
x=centrality(A,'hubs')                        % خطا؛ 'authorities' نیز
x=centrality(A,'pagerank','FollowProbability',0.5)  % خطا؛ نام مستند است
x=centrality(A,'degree','Importance',w)       % خطا؛ 'Cost' نیز
```

همان D2 و D3 گام ۲۵۴ است و هنوز باز است: خودحلقه در degree
بی‌جهت شمرده نمی‌شود، چهار گونهٔ مستند نیست، و گزینه‌ها نام
ترازی دارند (`Weights` و `Damping`) نه نام مستند.
اشاره: قطر در degree دو شمرده شود؛ گونه‌ها و نام‌های مستند
افزوده شوند و نام‌های ترازی به‌عنوان مترادف بمانند.

### D2 — بردار گره در degree و indegree و outdegree (360 عنصر)

```matlab
x=degree([0 1 0;1 0 1;0 1 0],[1 3])   % خطای اسکالر؛ مستند [1;1]
```

اشاره: آرگومان گره بردار بپذیرد و ستونی برگردد.

### D3 — conncomp با OutputForm سلولی نیست (90 عنصر)

```matlab
x=conncomp(A,'OutputForm','cell')   % خطا؛ مستند سلول مؤلفه‌هاست
```

### D4 — shortestpath: ترتیب خروجی و Method نام‌مقدار (180 عنصر)

```matlab
[p,d]=shortestpath([0 5 1;0 0 1;0 0 0],1,2,'Method','unweighted')
% خطا؛ مستند p=[1 2] و d=1 — ترتیب مستند [path,d] است، تراز [dist,path]
```

اشاره: جفت `'Method'` با چهار مقدار مستند پذیرفته شود؛
ترتیب خروجی تصمیم هماهنگ‌کننده است (شکستن قرارداد کنونی).

### D5 — پرچم رویداد bfsearch و dfsearch نیست (360 عنصر)

```matlab
x=bfsearch(A,1,'edgetonew')     % خطا
x=dfsearch(A,1,'finishnode')    % خطا؛ 'discovernode' و خویشان نیز
```

### D6 — graph با 'upper' و 'lower' نیست (8520 عنصر)

```matlab
x=graph([0 1 2;0 0 0;0 0 0],'upper')   % خطا؛ مستند ماتریس متقارن کامل
```

صورت نام گره (`graph(s,t,w,{'a','b','c'})`) نیز نیست و چون
جسم گراف در تراز نیست در شمار نیامد.
اشاره: `'upper'` و `'lower'` مثلث را آینه کنند.

### D7 — findedge وزن می‌دهد نه شمارهٔ یال؛ rmedge با شماره نیست (4342 عنصر)

```matlab
x=findedge([0 5 0;0 0 7;0 0 0],2,3)   % 7؛ مستند 2 (شمارهٔ یال)
y=rmedge([0 5;5 0],1)                  % خطا؛ مستند حذف یال 1
```

اشاره: شمارهٔ یال در ترتیب سطریِ ماتریس مجاورت برگردد
(نبوده 0، که کنونی درست است) و `rmedge(A,edgeID)` پذیرفته
شود. شکستن قرارداد کنونی findedge تصمیم هماهنگ‌کننده است.

### D8 — subgraph با ماسک منطقی نیست (2220 عنصر)

```matlab
x=subgraph(A,[true false true])   % خطا؛ مستند زیرگراف گره‌های true
```

### D9 — nearest با Method نیست (332 عنصر)

```matlab
[x,d]=nearest(A,1,2,'Method','unweighted')   % خطا
```

### D10 — minspantree با Type و خروجی pred نیست (90 عنصر)

```matlab
[T,p]=minspantree(A,'Type','forest')   % خطا
[T,p]=minspantree([0 1 4;1 0 2;4 2 0]) % p=3 مجموع است؛ مستند pred است
```

### D11 — toposort با Order و وزن منفی (780 عنصر)

```matlab
x=toposort([0 1;0 0],'Order','stable')   % خطا؛ گزینهٔ مستند است
x=toposort([0 -1;0 0])                  % خطای وزن منفی؛ مستند [1 2]
```

دومی همان D8 گام ۲۵۴ است: ورودی ناصفر یال است، هر وزنی.

### D12 — خروجی جایگشت isisomorphic نیست (90 عنصر)

```matlab
[tf,p]=isisomorphic(A,B)   % خطا؛ مستند جایگشت گره نیز برمی‌گردد
```

### D13 — کاتالوگ قدیم گام ۲۵۴ هنوز باز است (270 عنصر)

```matlab
[T,tot]=minspantree([0 0 5;0 0 1;5 1 0])  % tot=6؛ مستند 1 (یال صفر)
x=floyd([-2 1;1 0])                        % [0 1;1 0]؛ مستند خطای چرخهٔ منفی
x=daglongestpath([0 3;inf 0])              % خطا؛ مستند 3
```

## قراردادهای نامطمئنِ کنارگذاشته

در شمار نیامدند: closeness گسسته، بردار گره در
`neighbors`/`successors`/`predecessors`، شکل دقیق خروجی
رویدادهای جست‌وجو (زیر D5)، نام گره و جسم گراف و
`Edges`/`Nodes`، روش‌های نمایشی (`labelnode` و `highlight`
و `layout` و `plot`)، `centrality` با `'Cost'` فراتر از
پروب دستی (خطا وریفای شد، در شمار D1 نیست)، و قرارداد
Inf/منفیِ ناهمگون خانواده (D9 گام ۲۵۴، تصمیم هماهنگ‌کننده).

## آزمون‌ها

`test_fuzz338.py`: 18 آزمون، 5 سبز و 13
`expectedFailure` سنجاق‌شده بر D1 تا D13.
