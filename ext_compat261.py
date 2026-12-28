"""Plan-2 step 261 (Lane 1): image defect classes D2-D15.

Closes the catalogue from step 258 (ext_fuzz258.py: seeded
differential fuzz vs scipy.ndimage and closed-form MathWorks
contracts) by overriding the defective names; every override
delegates to the captured original for the forms the fuzz
proved exact, so no exact behaviour is reimplemented.
Witnesses are the MathWorks reference contracts:

- D2 bwboundaries: boundary sequences carry no repeated
  points (the tracing loop on thin objects is removed);
  object order follows the column-major scan (D3).
- D3 bwlabel/bwlabeln/bwconncomp: labels are assigned in
  column-major scan order, as MathWorks scans.
- D4 imhist: bin locations are a function of the image
  class, centres linspace over the class range ([0,1] for
  double, [0,255] for uint8), bins of width A/(n-1) centred
  on the locations; entropy/graythresh/multithresh use the
  same 256-bin histogram, so entropy agrees with
  entropyfilt.  Double data outside [0,1] keeps the Taraz
  data-range deviation (documented in the help), because
  Taraz scripts use 0..255 doubles.
- D5 fspecial: 'disk' weights are proportional to the pixel
  area inside the circle; 'motion' is the documented
  nearest-distance line kernel (fspecial('motion',3,45)
  reproduces the documented MATLAB values).
- D6 histeq: 64 bins by default, double output in [0,1],
  [J,T] transformation vector, hgram target form, integer
  class preserved.  Out-of-[0,1] double delegates.
- D7 imadjust: the default form maps stretchlim(I) onto
  the class range; empty low/high or bottom/top take the
  documented defaults; RGB default adjusts per channel.
- D8 documented forms: imbinarize 'adaptive' (adaptthresh,
  Sensitivity/ForegroundPolarity) and threshold-matrix form,
  imgradient 'intermediate'/'roberts'/'central' and the
  (Gx,Gy) form, imgradientxy 'centraldiff'/'roberts',
  imgaussfilt(I) with sigma default 0.5, imnoise 'localvar',
  imresize 'bicubic'/'cubic' and the Method/Antialiasing/
  OutputSize/Scale name-values.  edge 'approxcanny' and the
  imresize default method (bilinear, documented Taraz
  deviation) remain catalogued.
- D9 imdivide: double division by zero gives Inf/-Inf/NaN;
  integer division saturates in the integer class.
- D10 imfilter 'symmetric' mirror-reflects without
  repeating the edge pixel (scipy.ndimage mode='mirror'),
  in corr/conv and same/full forms; NaN input propagates
  instead of erroring.
- D11 imresize scale output size is ceil(scale*size).
- D12 imrotate 'crop' is the centre crop (floor offset) of
  the exact loose rotation, zero-padded where the rotated
  canvas is narrower than the input.
- D13 otsuthresh averages the plateau of maximisers, so
  graythresh equals otsuthresh(imhist(I)); multithresh
  N>=2 optimises on the 256-bin [0,1] histogram.
- D14 regionprops: PixelIdxList sorted column-major,
  Perimeter is the boundary-centre path length (1x1 -> 0,
  2x2 -> 4), Major/MinorAxisLength and Eccentricity from
  point second central moments (no 1/12 pixel-square term),
  and the fifteen missing properties (PixelList,
  ConvexArea, ConvexHull, ConvexImage, EulerNumber,
  Extrema, FilledArea, FilledImage, Image, SubarrayIdx,
  WeightedCentroid, Mean/Max/MinIntensity, PixelValues)
  plus the intensity-image form regionprops(L,I,props).
- D15 wiener2 explicit [m n] neighbourhood (and explicit
  noise) uses the same local-statistics filter as the
  exact default form, mirror padding included.
"""
import copy
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    multi_out = H["multi_out"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    SparseArray = H["SparseArray"]
    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    CAT = "پردازش تصویر"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def shim(it, nout):
        c = copy.copy(it)
        c._nout_stack = [nout]
        return c

    def raw_arr(v):
        return v if isinstance(v, np.ndarray) else None

    def farr(name, v):
        if text_of(v) is not None:
            err(name, "ورودی عددی می‌خواهد، نه رشته")
        try:
            return np.asarray(H["as_array"](v), dtype=float)
        except EvalError:
            err(name, "ورودی عددی می‌خواهد")

    def scalar_of(name, v, what="مقدار"):
        A = farr(name, v)
        if A.size != 1:
            err(name, f"{what} اسکالر است")
        return float(A.ravel()[0])

    def class_range(v):
        """(lo, hi, dtype) of the image class of value v."""
        r = raw_arr(v)
        if r is not None and r.dtype == bool:
            return 0.0, 1.0, r.dtype
        if r is not None and r.dtype.kind in "iu":
            info = np.iinfo(r.dtype)
            return float(info.min), float(info.max), r.dtype
        return 0.0, 1.0, None

    def in_unit(A):
        return bool(np.all(np.isfinite(A))
                    and A.min(initial=0) >= 0
                    and A.max(initial=0) <= 1)

    def hist_counts(A, lo, hi, n):
        """imhist binning: centres linspace(lo,hi,n), each bin
        the half-open interval of width (hi-lo)/(n-1) around
        its centre, so the index rounds to the nearest centre."""
        counts = np.zeros(n)
        v = A[np.isfinite(A)]
        if n == 1:
            counts[0] = v.size
            return counts
        idx = np.floor((v - lo) / (hi - lo) * (n - 1) + 0.5)
        idx = np.clip(idx, 0, n - 1).astype(int)
        np.add.at(counts, idx, 1)
        return counts

    def unit_counts(name, v):
        """256-bin class histogram, or None to delegate."""
        A = farr(name, v)
        if A.ndim != 2:
            return None, None
        lo, hi, dt = class_range(v)
        if dt is None and not in_unit(A):
            return None, None
        return hist_counts(A, lo, hi, 256), A

    # ------------------------------------------------------ D3 labels
    def relabel(L):
        L = np.asarray(L, dtype=float)
        labels = [x for x in np.unique(L) if x > 0]
        if not labels:
            return L
        flat = L.ravel(order="F")
        order = sorted(labels,
                       key=lambda x: int(np.argmax(flat == x)))
        out = np.zeros_like(L)
        for new, old in enumerate(order, 1):
            out[L == old] = new
        return out

    def bwlabel(it, a):
        L, n = ORIG["bwlabel"](shim(it, 2), list(a))
        return multi_out(it, [relabel(L), n])

    def bwlabeln(it, a):
        L, n = ORIG["bwlabeln"](shim(it, 2), list(a))
        return multi_out(it, [relabel(L), n])

    def bwconncomp(it, a):
        cc = ORIG["bwconncomp"](it, list(a))
        d = dict(cc.data[0][0])
        cells = [row[0] for row in d["PixelIdxList"].data]
        cells = [np.sort(np.asarray(c, dtype=float), axis=0)
                 for c in cells]
        cells.sort(key=lambda c: c.min() if c.size else math.inf)
        d["PixelIdxList"] = CellArray([[c] for c in cells])
        return StructArray(cc.fields, [[d]])

    # ------------------------------------------------------ D2 boundaries
    def bwboundaries(it, a):
        B, L, N, A = ORIG["bwboundaries"](shim(it, 4), list(a))
        L = np.asarray(L, dtype=float)
        n = int(np.asarray(N, dtype=float).ravel()[0])
        cells = [np.asarray(row[0], dtype=float)
                 for row in B.data] if B.data else []
        # remove tracing repeats, keeping first occurrence
        clean = []
        for c in cells:
            seen, rows = set(), []
            for r in c:
                key = (r[0], r[1])
                if key not in seen:
                    seen.add(key)
                    rows.append(r)
            clean.append(np.array(rows, dtype=float)
                         .reshape(-1, 2))
        # object order -> column-major scan (D3)
        if n > 1:
            flat = L.ravel(order="F")
            order = sorted(range(1, n + 1),
                           key=lambda x: int(np.argmax(flat == x)))
            if order != list(range(1, n + 1)):
                remap = {old: new for new, old
                         in enumerate(order, 1)}
                newL = L.copy()
                for old, new in remap.items():
                    newL[L == old] = new
                L = newL
                clean = [clean[old - 1] for old in order] \
                    + clean[n:]
                dense = np.asarray(A.full(), dtype=float)
                perm = [remap.get(i + 1, i + 1) - 1
                        for i in range(dense.shape[0])]
                inv = np.argsort(perm)
                dense = dense[np.ix_(inv, inv)]
                A = SparseArray(dense)
        return multi_out(
            it, [CellArray([[c] for c in clean]), L, N, A])

    # ------------------------------------------------------ D4 imhist
    def imhist(it, a):
        if not 1 <= len(a) <= 2:
            return ORIG["imhist"](it, list(a))
        A = farr("imhist", a[0])
        lo, hi, dt = class_range(a[0])
        if A.ndim != 2 or (dt is None and not in_unit(A)):
            return ORIG["imhist"](it, list(a))
        n = 2 if dt == bool else 256
        if len(a) == 2:
            second = farr("imhist", a[1])
            if second.size != 1:
                # indexed image + colormap: original form
                return ORIG["imhist"](it, list(a))
            n = int(second.ravel()[0])
            if n < 1 or second.ravel()[0] != n:
                err("imhist", "n عدد صحیح مثبت است")
        counts = hist_counts(A, lo, hi, n)
        centres = np.linspace(lo, hi, n) if n > 1 \
            else np.array([(lo + hi) / 2])
        return multi_out(it, [counts.reshape(-1, 1),
                              centres.reshape(-1, 1)])

    def entropy(it, a):
        counts, _A = unit_counts("entropy", a[0])
        if counts is None:
            return ORIG["entropy"](it, list(a))
        p = counts[counts > 0] / counts.sum()
        return np.array([[float(-(p * np.log2(p)).sum())]])

    # ------------------------------------------------------ D6 histeq
    def histeq(it, a):
        if not 1 <= len(a) <= 2:
            return ORIG["histeq"](it, list(a))
        A = farr("histeq", a[0])
        lo, hi, dt = class_range(a[0])
        if A.ndim != 2 or dt == bool \
                or (dt is None and not in_unit(A)):
            return ORIG["histeq"](it, list(a))
        n = 64
        hgram = None
        if len(a) == 2:
            second = farr("histeq", a[1])
            if second.size == 1:
                n = int(second.ravel()[0])
                if n < 2 or second.ravel()[0] != n:
                    err("histeq", "n عدد صحیح بزرگ‌تر از 1 است")
            elif second.ndim == 2 and 1 in second.shape:
                hgram = second.ravel().astype(float)
                if np.any(hgram < 0) or hgram.sum() <= 0:
                    err("histeq", "hgram شمارش نامنفی است")
                n = hgram.size
            else:
                return ORIG["histeq"](it, list(a))
        counts = hist_counts(A, lo, hi, 256)
        c0 = np.cumsum(counts)
        target = np.ones(n) * A.size / n if hgram is None \
            else hgram * (A.size / hgram.sum())
        c1 = np.cumsum(target)
        # documented choice: minimise |c1(T(k)) - c0(k)| with
        # T monotone and c1 overshoot at most half the count
        tbin = np.zeros(256, dtype=int)
        prev = 0
        for k in range(256):
            best, best_t = math.inf, prev
            for t in range(prev, n):
                if c1[t] - c0[k] > counts[k] / 2 \
                        and t > prev:
                    break
                d = abs(c1[t] - c0[k])
                if d < best - 1e-12:
                    best, best_t = d, t
            tbin[k] = best_t
            prev = best_t
        T = tbin / (n - 1) if n > 1 else np.zeros(256)
        idx = np.clip(np.floor((A - lo) / (hi - lo) * 255 + 0.5),
                      0, 255).astype(int)
        J = T[idx]
        if dt is not None:
            J = np.clip(np.round(lo + J * (hi - lo)),
                        lo, hi).astype(dt)
        return multi_out(it, [J, T.reshape(1, -1)])

    # ------------------------------------------------------ D7 imadjust
    def imadjust(it, a):
        if not a:
            return ORIG["imadjust"](it, list(a))
        A = farr("imadjust", a[0])
        lo_c, hi_c, dt = class_range(a[0])

        def empty(v):
            return text_of(v) is None and farr("imadjust", v).size == 0

        default = len(a) == 1 or (len(a) >= 2 and empty(a[1])) \
            or (len(a) >= 3 and empty(a[2]))
        if not default:
            return ORIG["imadjust"](it, list(a))
        if A.ndim == 3 and A.shape[2] == 3 and in_unit(A):
            return np.stack(
                [imadjust(it, [A[:, :, k]] + list(a[1:]))
                 for k in range(3)], axis=2)
        if A.ndim != 2 or (dt is None and not in_unit(A)):
            return ORIG["imadjust"](it, list(a))
        if len(a) >= 2 and not empty(a[1]):
            lh = farr("imadjust", a[1]).ravel()
            low, high = float(lh[0]), float(lh[1])
        else:
            lh = np.asarray(ORIG["stretchlim"](it, [a[0]]),
                            dtype=float).ravel()
            low, high = float(lh[0]), float(lh[1])
            if dt is None:
                pass  # stretchlim already in [0,1] units
        if len(a) >= 3 and not empty(a[2]):
            bt = farr("imadjust", a[2]).ravel()
            bottom, top = float(bt[0]), float(bt[1])
        else:
            bottom, top = lo_c, hi_c
        gamma = scalar_of("imadjust", a[3], "gamma") \
            if len(a) >= 4 else 1.0
        if high <= low:
            return np.full(A.shape, bottom)
        x = np.clip((A - low) / (high - low), 0, 1)
        J = bottom + (top - bottom) * x ** gamma
        if dt is not None and dt != bool:
            J = np.clip(np.round(J), lo_c, hi_c).astype(dt)
        return J

    # ------------------------------------------------------ D5 fspecial
    def disk_kernel(radius):
        size = 2 * int(math.ceil(radius)) + 1
        c = size // 2
        h = np.zeros((size, size))
        xs_base = np.linspace(-0.5, 0.5, 2001)
        for i in range(size):
            for j in range(size):
                x0, y0 = j - c, i - c
                corners = [(x0 + dx, y0 + dy)
                           for dx in (-0.5, 0.5)
                           for dy in (-0.5, 0.5)]
                if all(x * x + y * y <= radius ** 2
                       for x, y in corners):
                    h[i, j] = 1.0
                    continue
                nx = max(abs(x0) - 0.5, 0.0)
                ny = max(abs(y0) - 0.5, 0.0)
                if nx * nx + ny * ny >= radius ** 2:
                    continue
                xs = x0 + xs_base
                ymax = np.sqrt(np.maximum(
                    0.0, radius ** 2 - xs ** 2))
                height = np.clip(
                    np.minimum(ymax, y0 + 0.5)
                    - np.maximum(-ymax, y0 - 0.5), 0, None)
                # Simpson on 400 intervals
                w = np.ones(2001)
                w[1:-1:2] = 4
                w[2:-1:2] = 2
                h[i, j] = float((w * height).sum()
                                * (1.0 / 2000) / 3)
        h = (h + h.T) / 2
        h = (h + np.flipud(h) + np.fliplr(h)
             + np.rot90(h, 2)) / 4
        return h / h.sum()

    def motion_kernel(length, theta):
        length = max(1.0, length)
        half = (length - 1) / 2
        phi = math.radians(theta % 180)
        c, s = math.cos(phi), math.sin(phi)
        xsign = 0 if abs(c) < 1e-12 else (1 if c > 0 else -1)
        eps = np.finfo(float).eps
        sx = int(np.fix(half * c + xsign - length * eps)) \
            if xsign else 0
        sy = int(np.fix(half * s + 1 - length * eps))
        xs = np.arange(0, sx + xsign, xsign, dtype=float) \
            if xsign else np.array([0.0])
        ys = np.arange(0, sy + 1, dtype=float)
        x, y = np.meshgrid(xs, ys)
        dist = y * c - x * s
        rad = np.sqrt(x ** 2 + y ** 2)
        last = (rad >= half) & (np.abs(dist) <= 1)
        if abs(c) > 1e-12 and np.any(last):
            x2 = half - np.abs((x[last] + dist[last] * s) / c)
            dist[last] = np.sqrt(dist[last] ** 2 + x2 ** 2)
        d = 1 + eps - np.abs(dist)
        d[d < 0] = 0
        H = np.zeros((2 * d.shape[0] - 1, 2 * d.shape[1] - 1))
        H[:d.shape[0], :d.shape[1]] = np.rot90(d, 2)
        H[d.shape[0] - 1:, d.shape[1] - 1:] = d
        H = H / (H.sum() + eps * length * length)
        if c > 0:
            H = np.flipud(H)
        return H

    def fspecial(it, a):
        kind = text_of(a[0]).strip().lower() if a else ""
        if kind == "disk":
            radius = scalar_of("fspecial", a[1], "radius") \
                if len(a) >= 2 else 5.0
            if radius <= 0:
                err("fspecial", "شعاع باید مثبت باشد")
            return disk_kernel(radius)
        if kind == "motion":
            length = scalar_of("fspecial", a[1], "len") \
                if len(a) >= 2 else 9.0
            theta = scalar_of("fspecial", a[2], "theta") \
                if len(a) >= 3 else 0.0
            return motion_kernel(length, theta)
        return ORIG["fspecial"](it, list(a))

    # ------------------------------------------------------ D8 forms
    def imbinarize(it, a):
        if len(a) >= 2 and text_of(a[1]) is not None \
                and text_of(a[1]).strip().lower() == "adaptive":
            sensitivity, polarity = 0.5, "bright"
            rest = list(a[2:])
            while rest:
                if len(rest) < 2 or text_of(rest[0]) is None:
                    err("imbinarize", "جفت نام-مقدار می‌خواهد")
                name = text_of(rest[0]).strip().lower()
                if name == "sensitivity":
                    sensitivity = scalar_of(
                        "imbinarize", rest[1], "Sensitivity")
                elif name == "foregroundpolarity":
                    polarity = text_of(rest[1]).strip().lower()
                    if polarity not in ("bright", "dark"):
                        err("imbinarize",
                            "ForegroundPolarity برابر 'bright' "
                            "یا 'dark' است")
                else:
                    err("imbinarize",
                        f"گزینهٔ '{name}' برای 'adaptive' نیست؛ "
                        "Sensitivity و ForegroundPolarity هست")
                rest = rest[2:]
            A = farr("imbinarize", a[0])
            lo, hi, dt = class_range(a[0])
            T = np.asarray(
                ORIG["adaptthresh"](
                    it, [a[0], np.array([[sensitivity]]),
                         "ForegroundPolarity", polarity]),
                dtype=float)
            An = (A - lo) / (hi - lo) if dt is not None else A
            # polarity only sets the adaptthresh scale
            # factor; binarisation is always I > T
            return An > T
        if len(a) == 2 and text_of(a[1]) is None:
            A = farr("imbinarize", a[0])
            T = farr("imbinarize", a[1])
            if T.size > 1:
                if T.shape != A.shape:
                    err("imbinarize", "T هم‌اندازهٔ I است")
                lo, hi, dt = class_range(a[0])
                An = (A - lo) / (hi - lo) if dt is not None else A
                return An > T
        return ORIG["imbinarize"](it, list(a))

    def roberts(A):
        down = np.vstack([A[1:], A[-1:]])
        right = np.hstack([A[:, 1:], A[:, -1:]])
        diag = np.vstack([right[1:], right[-1:]])
        return A - diag, right - down

    def gradient_xy(it, A, method):
        if method == "roberts":
            return roberts(A)
        gx, gy = ORIG["imgradientxy"](shim(it, 2),
                                      [A, method])
        return np.asarray(gx, float), np.asarray(gy, float)

    _GRAD_ALIAS = {"centraldiff": "central",
                   "centraldifference": "central",
                   "intermediatedifference": "intermediate"}

    def imgradientxy(it, a):
        if len(a) >= 2 and text_of(a[1]) is not None:
            method = text_of(a[1]).strip().lower()
            if method in _GRAD_ALIAS:
                return ORIG["imgradientxy"](
                    it, [a[0], _GRAD_ALIAS[method]])
            if method == "roberts":
                gx, gy = roberts(farr("imgradientxy", a[0]))
                return multi_out(it, [gx, gy])
        return ORIG["imgradientxy"](it, list(a))

    def imgradient(it, a):
        if len(a) == 2 and text_of(a[1]) is None:
            gx = farr("imgradient", a[0])
            gy = farr("imgradient", a[1])
            if gx.shape != gy.shape:
                err("imgradient", "Gx و Gy هم‌اندازه‌اند")
        elif len(a) >= 2 and text_of(a[1]) is not None:
            method = text_of(a[1]).strip().lower()
            method = _GRAD_ALIAS.get(method, method)
            if method not in ("intermediate", "roberts",
                              "central"):
                return ORIG["imgradient"](it, list(a))
            gx, gy = gradient_xy(
                it, farr("imgradient", a[0]), method)
        else:
            return ORIG["imgradient"](it, list(a))
        mag = np.hypot(gx, gy)
        direction = np.degrees(np.arctan2(-gy, gx))
        return multi_out(it, [mag, direction])

    def imgaussfilt(it, a):
        if len(a) == 1 or (len(a) >= 2
                           and text_of(a[1]) is not None):
            return ORIG["imgaussfilt"](
                it, [a[0], np.array([[0.5]])] + list(a[1:]))
        return ORIG["imgaussfilt"](it, list(a))

    def imnoise(it, a):
        if len(a) >= 2 and text_of(a[1]) is not None \
                and text_of(a[1]).strip().lower() == "localvar":
            if len(a) != 3:
                err("imnoise", "J = imnoise(I, 'localvar', V)")
            A = farr("imnoise", a[0])
            V = farr("imnoise", a[2])
            if V.size not in (1, A.size) \
                    or (V.size > 1 and V.shape != A.shape):
                err("imnoise", "V هم‌اندازهٔ I است")
            if np.any(V < 0):
                err("imnoise", "واریانس نامنفی است")
            rng = getattr(it, "_rng", None)
            if rng is None:
                rng = np.random.default_rng()
            J = A + np.sqrt(V) * rng.standard_normal(A.shape)
            lo, hi, dt = class_range(a[0])
            if dt is not None and dt != bool:
                J = np.clip(np.round(J), lo, hi).astype(dt)
            elif dt is None and in_unit(A):
                J = np.clip(J, 0, 1)
            return J
        return ORIG["imnoise"](it, list(a))

    # ------------------------------------------------------ D9 imdivide
    def imdivide(it, a):
        if len(a) != 2:
            return ORIG["imdivide"](it, list(a))
        X = farr("imdivide", a[0])
        Y = farr("imdivide", a[1])
        if X.shape != Y.shape and X.size != 1 and Y.size != 1:
            err("imdivide", "X و Y هم‌اندازه یا یکی اسکالر است")
        with np.errstate(divide="ignore", invalid="ignore"):
            Z = X / Y
        for v in a:
            r = raw_arr(v)
            if r is not None and r.dtype.kind in "iu":
                info = np.iinfo(r.dtype)
                Z = np.clip(np.floor(np.abs(Z) + 0.5)
                            * np.sign(Z), info.min, info.max)
                Z = np.where(np.isnan(Z), 0, Z).astype(r.dtype)
                break
        return Z

    # ------------------------------------------------------ D10 imfilter
    def imfilter(it, a):
        if len(a) < 2:
            return ORIG["imfilter"](it, list(a))
        A = farr("imfilter", a[0])
        h = farr("imfilter", a[1])
        pad, size, conv = 0.0, "same", False
        for opt in a[2:]:
            t = text_of(opt)
            if t is None:
                pad = scalar_of("imfilter", opt, "پد")
                continue
            t = t.strip().lower()
            if t in ("symmetric", "replicate", "circular"):
                pad = t
            elif t in ("same", "full"):
                size = t
            elif t in ("conv", "convolution"):
                conv = True
            elif t in ("corr", "correlation"):
                conv = False
            else:
                return ORIG["imfilter"](it, list(a))
        if pad != "symmetric" and np.all(np.isfinite(A)) \
                and np.all(np.isfinite(h)):
            return ORIG["imfilter"](it, list(a))
        if A.ndim not in (2, 3) or h.ndim != 2:
            return ORIG["imfilter"](it, list(a))
        if conv:
            h = h[::-1, ::-1]
        kh, kw = h.shape
        ar, ac = (kh - 1) // 2, (kw - 1) // 2
        pages = [A] if A.ndim == 2 else \
            [A[:, :, k] for k in range(A.shape[2])]
        out_pages = []
        for P0 in pages:
            H, W = P0.shape
            if size == "same":
                pads = ((ar, kh - 1 - ar), (ac, kw - 1 - ac))
                out_shape = (H, W)
            else:
                pads = ((kh - 1, kh - 1), (kw - 1, kw - 1))
                out_shape = (H + kh - 1, W + kw - 1)
            if pad == "symmetric":
                P = np.pad(P0, pads, mode="reflect")
            elif pad == "replicate":
                P = np.pad(P0, pads, mode="edge")
            elif pad == "circular":
                P = np.pad(P0, pads, mode="wrap")
            else:
                P = np.pad(P0, pads, constant_values=pad)
            out = np.zeros(out_shape)
            for u in range(kh):
                for v in range(kw):
                    if size == "same":
                        out += h[u, v] * P[u:u + H, v:v + W]
                    else:
                        out += h[u, v] * P[u:u + out_shape[0],
                                           v:v + out_shape[1]]
            out_pages.append(out)
        return out_pages[0] if A.ndim == 2 else \
            np.stack(out_pages, axis=2)

    # ------------------------------------------------------ D11/D8 imresize
    def _cubic_kernel(t):
        a = -0.5
        t = np.abs(t)
        return np.where(
            t <= 1, (a + 2) * t ** 3 - (a + 3) * t ** 2 + 1,
            np.where(t < 2,
                     a * t ** 3 - 5 * a * t ** 2 + 8 * a * t
                     - 4 * a, 0.0))

    def _resize_weights(n_in, n_out, method, antialias):
        scale = n_out / n_in
        W = np.zeros((n_out, n_in))
        for j in range(n_out):
            x = (j + 0.5) / scale - 0.5
            if method in ("bicubic", "cubic"):
                support = 2.0
                kernel = _cubic_kernel
            else:  # bilinear, antialiased form only
                support = 1.0
                kernel = lambda t: np.maximum(0, 1 - np.abs(t))
            widen = 1.0 / scale if antialias and scale < 1 \
                else 1.0
            lo = int(math.floor(x - support * widen)) + 1
            hi = int(math.ceil(x + support * widen)) - 1
            idx = np.arange(lo, hi + 1)
            w = kernel((idx - x) / widen)
            if n_in == 1:
                mapped = np.zeros_like(idx)
            else:
                period = 2 * (n_in - 1)
                mapped = np.mod(idx, period)
                mapped = np.where(mapped > n_in - 1,
                                  period - mapped, mapped)
            np.add.at(W[j], mapped, w)
            if W[j].sum() != 0:
                W[j] /= W[j].sum()
        return W

    def imresize(it, a):
        if len(a) < 2:
            return ORIG["imresize"](it, list(a))
        A = farr("imresize", a[0])
        if A.ndim not in (2, 3):
            return ORIG["imresize"](it, list(a))
        rest = list(a[1:])
        method, antialias = None, None
        out_size, scale = None, None
        # positional scale or [rows cols]
        if rest and text_of(rest[0]) is None:
            v = farr("imresize", rest[0])
            if v.size == 1:
                scale = float(v.ravel()[0])
            elif v.size == 2:
                out_size = [float(x) for x in v.ravel()]
            else:
                return ORIG["imresize"](it, list(a))
            rest = rest[1:]
        if rest and text_of(rest[0]) is not None \
                and text_of(rest[0]).strip().lower() in (
                    "nearest", "bilinear", "bicubic", "cubic",
                    "box", "triangle", "lanczos2", "lanczos3"):
            method = text_of(rest[0]).strip().lower()
            rest = rest[1:]
        while rest:
            if len(rest) < 2 or text_of(rest[0]) is None:
                return ORIG["imresize"](it, list(a))
            name = text_of(rest[0]).strip().lower()
            if name == "method":
                method = text_of(rest[1]).strip().lower()
            elif name == "antialiasing":
                antialias = bool(
                    farr("imresize", rest[1]).ravel()[0])
            elif name == "outputsize":
                out_size = [float(x) for x in
                            farr("imresize", rest[1]).ravel()]
            elif name == "scale":
                sv = farr("imresize", rest[1]).ravel()
                scale = float(sv[0]) if sv.size == 1 else \
                    [float(sv[0]), float(sv[1])]
            else:
                return ORIG["imresize"](it, list(a))
            rest = rest[2:]
        H, W = A.shape[:2]
        if out_size is not None:
            rows, cols = out_size
            if math.isnan(rows) and math.isnan(cols):
                err("imresize", "یک بعد OutputSize عدد است")
            if math.isnan(rows):
                rows = math.ceil(cols / W * H)
            if math.isnan(cols):
                cols = math.ceil(rows / H * W)
            out_size = [int(rows), int(cols)]
        elif scale is not None:
            if isinstance(scale, list):
                out_size = [math.ceil(scale[0] * H),
                            math.ceil(scale[1] * W)]
            else:
                if scale <= 0:
                    err("imresize", "scale مثبت است")
                out_size = [math.ceil(scale * H),
                            math.ceil(scale * W)]
        else:
            return ORIG["imresize"](it, list(a))
        if method is None:
            method = "bilinear"  # documented Taraz deviation
        if method in ("nearest", "bilinear") and not (
                method == "bilinear" and antialias):
            return ORIG["imresize"](
                it, [a[0], np.array([out_size], dtype=float),
                     method])
        if method not in ("bicubic", "cubic", "bilinear"):
            err("imresize",
                f"روش '{method}' نیست؛ nearest و bilinear و "
                "bicubic هست")
        if antialias is None:
            antialias = True
        Wr = _resize_weights(H, out_size[0], method, antialias)
        Wc = _resize_weights(W, out_size[1], method, antialias)
        pages = [A] if A.ndim == 2 else \
            [A[:, :, k] for k in range(A.shape[2])]
        out = [Wr @ P @ Wc.T for P in pages]
        J = out[0] if A.ndim == 2 else np.stack(out, axis=2)
        lo, hi, dt = class_range(a[0])
        if dt is not None and dt != bool:
            J = np.clip(np.round(J), lo, hi).astype(dt)
        return J

    # ------------------------------------------------------ D12 imrotate
    def imrotate(it, a):
        crop = any(text_of(x) is not None
                   and text_of(x).strip().lower() == "crop"
                   for x in a[1:])
        if not crop:
            return ORIG["imrotate"](it, list(a))
        A = farr("imrotate", a[0])
        loose_args = [x for x in a
                      if not (text_of(x) is not None
                              and text_of(x).strip().lower()
                              == "crop")]
        loose = np.asarray(
            ORIG["imrotate"](it, loose_args + ["loose"]),
            dtype=float)
        H, W = A.shape[:2]
        out = np.zeros((H, W) + loose.shape[2:])
        r0 = (loose.shape[0] - H) // 2
        c0 = (loose.shape[1] - W) // 2
        rs, re = max(r0, 0), min(r0 + H, loose.shape[0])
        cs, ce = max(c0, 0), min(c0 + W, loose.shape[1])
        out[rs - r0:re - r0, cs - c0:ce - c0] = \
            loose[rs:re, cs:ce]
        return out

    # ------------------------------------------------------ D13 thresholds
    def _otsu(counts):
        counts = np.asarray(counts, dtype=float).ravel()
        n = counts.size
        if n < 2 or counts.sum() <= 0:
            err("otsuthresh", "counts شمارش نامنفی ناتهی است")
        p = counts / counts.sum()
        omega = np.cumsum(p)
        mu = np.cumsum(p * np.arange(n))
        total_var = float((p * np.arange(n) ** 2).sum()
                          - mu[-1] ** 2)
        if total_var <= 0:
            return 0.0, 0.0
        w0, w1 = omega[:-1], 1 - omega[:-1]
        valid = (w0 > 0) & (w1 > 0)
        sb = np.zeros(n - 1)
        mu0 = np.where(valid, mu[:-1] / np.where(valid, w0, 1), 0)
        mu1 = np.where(valid,
                       (mu[-1] - mu[:-1])
                       / np.where(valid, w1, 1), 0)
        sb = w0 * w1 * (mu0 - mu1) ** 2
        sb[~valid] = -1
        best = sb.max()
        plateau = np.nonzero(sb >= best - 1e-12)[0]
        level = float(plateau.mean() / (n - 1))
        return level, float(best / total_var)

    def otsuthresh(it, a):
        A = farr("otsuthresh", a[0])
        if A.ndim == 2 and 1 not in A.shape:
            counts, _ = unit_counts("otsuthresh", a[0])
            if counts is None:
                return ORIG["otsuthresh"](it, list(a))
        else:
            counts = A.ravel()
        level, em = _otsu(counts)
        return multi_out(it, [np.array([[level]]),
                              np.array([[em]])])

    def graythresh(it, a):
        counts, _ = unit_counts("graythresh", a[0])
        if counts is None:
            return ORIG["graythresh"](it, list(a))
        level, em = _otsu(counts)
        return multi_out(it, [np.array([[level]]),
                              np.array([[em]])])

    def multithresh(it, a):
        counts, _ = unit_counts("multithresh", a[0])
        if counts is None:
            return ORIG["multithresh"](it, list(a))
        N = int(scalar_of("multithresh", a[1], "N")) \
            if len(a) >= 2 else 1
        if N < 1:
            err("multithresh", "N عدد صحیح مثبت است")
        if N == 1:
            level, em = _otsu(counts)
            return multi_out(it, [np.array([[level]]),
                                  np.array([[em]])])
        p = counts / counts.sum()
        omega = np.concatenate([[0], np.cumsum(p)])
        mu = np.concatenate([[0],
                             np.cumsum(p * np.arange(256))])
        total_var = float((p * np.arange(256) ** 2).sum()
                          - mu[-1] ** 2)

        def seg(i, j):
            """mu^2/w of bins i..j-1, -inf when empty."""
            w = omega[j] - omega[i]
            if w <= 0:
                return -math.inf
            m = mu[j] - mu[i]
            return m * m / w

        if N == 2:
            # exact plateau average over all optimal pairs
            t1 = np.arange(254)[:, None]
            t2 = np.arange(1, 255)[None, :]
            w = np.stack(np.broadcast_arrays(
                omega[t1 + 1],
                omega[t2 + 1] - omega[t1 + 1],
                1 - omega[t2 + 1]))
            m = np.stack(np.broadcast_arrays(
                mu[t1 + 1],
                mu[t2 + 1] - mu[t1 + 1],
                mu[-1] - mu[t2 + 1]))
            with np.errstate(divide="ignore", invalid="ignore"):
                obj = np.sum(
                    np.where(w > 0, m ** 2
                             / np.where(w > 0, w, 1), 0),
                    axis=0)
            obj[t2 <= t1] = -math.inf
            best = obj.max()
            pairs = np.argwhere(obj >= best - 1e-12)
            thresh = np.array([pairs[:, 0].mean(),
                               (pairs[:, 1] + 1).mean()]) / 255
            between = best - mu[-1] ** 2
        else:
            # exact DP for the optimum (first maximiser kept)
            K = N + 1
            dp = np.full((K + 1, 257), -math.inf)
            back = np.zeros((K + 1, 257), dtype=int)
            dp[0, 0] = 0
            segmat = np.full((257, 257), -math.inf)
            for i in range(256):
                w = omega[i + 1:] - omega[i]
                m = mu[i + 1:] - mu[i]
                segmat[i, i + 1:] = np.where(
                    w > 0, m ** 2 / np.where(w > 0, w, 1), 0)
            for k in range(1, K + 1):
                cand = dp[k - 1][:, None] + segmat
                back[k] = np.argmax(cand, axis=0)
                dp[k] = cand[back[k], np.arange(257)]
            # plateau average: a cut after k segments at bin
            # boundary j is optimal when forward + backward
            # DP reaches the optimum there
            bwd = np.full((K + 1, 257), -math.inf)
            bwd[0, 256] = 0
            for k in range(1, K + 1):
                cand = segmat + bwd[k - 1][None, :]
                bwd[k] = cand.max(axis=1)
            optimum = dp[K, 256]
            thresh = []
            for k in range(1, K):
                feasible = np.nonzero(
                    dp[k] + bwd[K - k] >= optimum - 1e-9)[0]
                feasible = feasible[(feasible >= 1)
                                    & (feasible <= 255)]
                thresh.append((feasible.mean() - 1) / 255)
            thresh = np.array(thresh)
            between = dp[K, 256] - mu[-1] ** 2
        em = float(between / total_var) if total_var > 0 else 0.0
        return multi_out(it, [thresh.reshape(1, -1),
                              np.array([[em]])])

    # ------------------------------------------------------ D15 wiener2
    def wiener2(it, a):
        if len(a) < 2 or text_of(a[1]) is not None:
            return ORIG["wiener2"](it, list(a))
        nhood = farr("wiener2", a[1]).ravel()
        if nhood.size != 2:
            return ORIG["wiener2"](it, list(a))
        A = farr("wiener2", a[0])
        if A.ndim != 2:
            return ORIG["wiener2"](it, list(a))
        m, n = int(nhood[0]), int(nhood[1])
        if m < 1 or n < 1:
            err("wiener2", "همسایگی [m n] مثبت است")
        noise = scalar_of("wiener2", a[2], "noise") \
            if len(a) >= 3 else None
        pr, pc = m // 2, n // 2
        P = np.pad(A, ((pr, m - 1 - pr), (pc, n - 1 - pc)),
                   mode="reflect")

        def box(X):
            S = np.pad(X, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
            return (S[m:, n:] - S[:-m, n:] - S[m:, :-n]
                    + S[:-m, :-n]) / (m * n)

        mu = box(P)
        var = np.maximum(box(P * P) - mu ** 2, 0)
        if noise is None:
            noise = float(var.mean())
        gain = np.maximum(0, var - noise) \
            / np.maximum(var, noise)
        gain = np.where(np.maximum(var, noise) > 0, gain, 0)
        J = mu + gain * (A - mu)
        return multi_out(it, [J, np.array([[float(noise)]])])

    # ------------------------------------------------------ D14 regionprops
    _RP_KNOWN = ["Area", "Centroid", "BoundingBox", "Perimeter",
                 "Extent", "EquivDiameter", "MajorAxisLength",
                 "MinorAxisLength", "Orientation", "Eccentricity",
                 "Solidity", "PixelIdxList"]
    _RP_NEW = ["PixelList", "ConvexArea", "ConvexHull",
               "ConvexImage", "EulerNumber", "Extrema",
               "FilledArea", "FilledImage", "Image",
               "SubarrayIdx", "WeightedCentroid",
               "MeanIntensity", "MaxIntensity", "MinIntensity",
               "PixelValues"]
    _RP_INTENSITY = {"WeightedCentroid", "MeanIntensity",
                     "MaxIntensity", "MinIntensity",
                     "PixelValues"}

    def _components(mask, conn):
        H, W = mask.shape
        seen = np.zeros_like(mask)
        comps = []
        steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if conn == 8:
            steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        for i in range(H):
            for j in range(W):
                if mask[i, j] and not seen[i, j]:
                    stack, pts = [(i, j)], []
                    seen[i, j] = True
                    while stack:
                        r, c = stack.pop()
                        pts.append((r, c))
                        for dr, dc in steps:
                            nr, nc = r + dr, c + dc
                            if 0 <= nr < H and 0 <= nc < W \
                                    and mask[nr, nc] \
                                    and not seen[nr, nc]:
                                seen[nr, nc] = True
                                stack.append((nr, nc))
                    comps.append(pts)
        return comps

    def _filled(mask):
        # background reachable from the border (4-conn) is
        # exterior; the rest is holes
        H, W = mask.shape
        exterior = np.zeros_like(mask)
        stack = [(i, j) for i in range(H) for j in (0, W - 1)
                 if not mask[i, j]] + \
                [(i, j) for j in range(W) for i in (0, H - 1)
                 if not mask[i, j]]
        for i, j in stack:
            exterior[i, j] = True
        while stack:
            r, c = stack.pop()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < H and 0 <= nc < W \
                        and not mask[nr, nc] \
                        and not exterior[nr, nc]:
                    exterior[nr, nc] = True
                    stack.append((nr, nc))
        return ~exterior

    def _perimeter(mask):
        # Moore-Neighbour tracing of boundary-pixel centres;
        # distance between adjoining traced pixels
        pts = np.argwhere(mask)
        if len(pts) <= 1:
            return 0.0
        P = np.pad(mask, 1)
        start = tuple(pts[np.lexsort((pts[:, 1], pts[:, 0]))[0]]
                      + 1)
        dirs = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0),
                (1, -1), (0, -1), (-1, -1)]
        path = [start]
        current, back = start, 6  # entered from the west
        for _ in range(8 * len(pts) + 16):
            found = None
            for k in range(1, 9):
                d = (back + k) % 8
                nr = current[0] + dirs[d][0]
                nc = current[1] + dirs[d][1]
                if P[nr, nc]:
                    found = ((nr, nc), (d + 4) % 8)
                    break
            if found is None:
                break
            nxt, back = found
            if nxt == start and len(path) > 1:
                break
            path.append(nxt)
            current = nxt
        total = 0.0
        for (r1, c1), (r2, c2) in zip(path, path[1:] + path[:1]):
            total += math.hypot(r2 - r1, c2 - c1)
        return total

    def _hull(points):
        pts = sorted(set(points))
        if len(pts) <= 1:
            return pts

        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) \
                - (a[1] - o[1]) * (b[0] - o[0])

        lower, upper = [], []
        for p in pts:
            while len(lower) >= 2 \
                    and cross(lower[-2], lower[-1], p) <= 0:
                lower.pop()
            lower.append(p)
        for p in reversed(pts):
            while len(upper) >= 2 \
                    and cross(upper[-2], upper[-1], p) <= 0:
                upper.pop()
            upper.append(p)
        return lower[:-1] + upper[:-1]

    def regionprops(it, a):
        if not a or text_of(a[0]) is not None:
            return ORIG["regionprops"](it, list(a))
        L = farr("regionprops", a[0])
        if L.ndim != 2:
            return ORIG["regionprops"](it, list(a))
        rest = list(a[1:])
        intensity = None
        if rest and text_of(rest[0]) is None \
                and not isinstance(rest[0], (CellArray,
                                             StructArray)):
            cand = farr("regionprops", rest[0])
            if cand.shape == L.shape:
                intensity = cand
                rest = rest[1:]
        requested = None
        basic = False
        if rest:
            requested = []
            for x in rest:
                t = text_of(x)
                if t is not None:
                    requested.append(t.strip())
                elif isinstance(x, CellArray):  # cellstr
                    requested += [str(c) for row in x.data
                                  for c in row]
                else:
                    return ORIG["regionprops"](it, list(a))
            lowered = [r.lower() for r in requested]
            if lowered == ["basic"]:
                basic, requested = True, None
            elif lowered == ["all"]:
                requested = _RP_KNOWN + _RP_NEW
                if intensity is None:
                    requested = [r for r in requested
                                 if r not in _RP_INTENSITY]
            else:
                canon = {p.lower(): p
                         for p in _RP_KNOWN + _RP_NEW}
                if any(r.lower() not in canon for r in requested):
                    bad = [r for r in requested
                           if r.lower() not in canon][0]
                    err("regionprops",
                        f"ویژگی ناشناخته '{bad}'")
                requested = [canon[r.lower()] for r in requested]
        labels = sorted(x for x in np.unique(L) if x > 0)
        known = [r for r in (requested or [])
                 if r in _RP_KNOWN]
        if basic:
            stats = ORIG["regionprops"](it, [a[0], "basic"])
        elif requested is None:
            stats = ORIG["regionprops"](it, [a[0]])
        elif known:
            stats = ORIG["regionprops"](it, [a[0]] + known)
        else:
            stats = ORIG["regionprops"](it, [a[0], "Area"])
        dicts = [dict(d) for d in stats.data[0]] \
            if stats.data and stats.data[0] else []
        if len(dicts) != len(labels):
            return stats
        fields = list(stats.fields)
        want = requested if requested is not None else fields
        for d, lab in zip(dicts, labels):
            mask = L == lab
            rows, cols = np.nonzero(mask)
            idx = np.sort(cols * L.shape[0] + rows + 1)
            order = np.argsort(cols * L.shape[0] + rows)
            rows, cols = rows[order], cols[order]
            r0, r1 = rows.min(), rows.max()
            c0, c1 = cols.min(), cols.max()
            if "PixelIdxList" in d:
                d["PixelIdxList"] = idx.reshape(-1, 1).astype(float)
            if "Perimeter" in d:
                d["Perimeter"] = np.array([[_perimeter(mask)]])
            x, y = cols + 1.0, rows + 1.0
            cx, cy = x.mean(), y.mean()
            cov = np.array(
                [[np.mean((x - cx) ** 2),
                  np.mean((x - cx) * (y - cy))],
                 [np.mean((x - cx) * (y - cy)),
                  np.mean((y - cy) ** 2)]])
            evals = np.linalg.eigvalsh(cov)[::-1]
            evals = np.maximum(evals, 0)
            if "MajorAxisLength" in d:
                d["MajorAxisLength"] = np.array(
                    [[4 * math.sqrt(evals[0])]])
            if "MinorAxisLength" in d:
                d["MinorAxisLength"] = np.array(
                    [[4 * math.sqrt(evals[1])]])
            if "Eccentricity" in d:
                d["Eccentricity"] = np.array([[
                    math.sqrt(1 - evals[1] / evals[0])
                    if evals[0] > 0 else 0.0]])
            filled = _filled(mask)
            for prop in want:
                if prop in d:
                    continue
                if prop == "PixelList":
                    d[prop] = np.stack([x, y], axis=1)
                elif prop == "Image":
                    d[prop] = mask[r0:r1 + 1, c0:c1 + 1]
                elif prop == "FilledImage":
                    d[prop] = filled[r0:r1 + 1, c0:c1 + 1]
                elif prop == "FilledArea":
                    d[prop] = np.array([[float(filled.sum())]])
                elif prop == "EulerNumber":
                    holes = _components(filled & ~mask, 4)
                    d[prop] = np.array([[
                        float(len(_components(mask, 8))
                              - len(holes))]])
                elif prop == "SubarrayIdx":
                    d[prop] = CellArray([[
                        np.arange(r0 + 1, r1 + 2,
                                  dtype=float).reshape(-1, 1),
                        np.arange(c0 + 1, c1 + 2,
                                  dtype=float).reshape(-1, 1)]])
                elif prop in ("ConvexArea", "ConvexHull",
                              "ConvexImage"):
                    corners = [(c + dx, r + dy)
                               for r, c in zip(rows, cols)
                               for dx in (0.5, 1.5)
                               for dy in (0.5, 1.5)]
                    hull = _hull(corners)
                    if prop == "ConvexHull":
                        pts = hull + hull[:1] if len(hull) > 1 \
                            else hull
                        d[prop] = np.array(pts, dtype=float) \
                            .reshape(-1, 2)
                    else:
                        img = np.zeros((r1 - r0 + 1,
                                        c1 - c0 + 1), bool)
                        for i in range(img.shape[0]):
                            for j in range(img.shape[1]):
                                px, py = c0 + j + 1, r0 + i + 1
                                inside = True
                                for (x1, y1), (x2, y2) in zip(
                                        hull,
                                        hull[1:] + hull[:1]):
                                    if (x2 - x1) * (py - y1) \
                                            - (y2 - y1) \
                                            * (px - x1) < -1e-12:
                                        inside = False
                                        break
                                img[i, j] = inside
                        if prop == "ConvexImage":
                            d[prop] = img
                        else:
                            d[prop] = np.array(
                                [[float(img.sum())]])
                elif prop == "Extrema":
                    top = rows.min()
                    bottom = rows.max()
                    left = cols.min()
                    right = cols.max()
                    d[prop] = np.array([
                        [cols[rows == top].min() + 1, top + 1],
                        [cols[rows == top].max() + 1, top + 1],
                        [right + 1, rows[cols == right].min() + 1],
                        [right + 1, rows[cols == right].max() + 1],
                        [cols[rows == bottom].max() + 1,
                         bottom + 1],
                        [cols[rows == bottom].min() + 1,
                         bottom + 1],
                        [left + 1, rows[cols == left].max() + 1],
                        [left + 1, rows[cols == left].min() + 1],
                    ], dtype=float)
                elif prop in _RP_INTENSITY:
                    if intensity is None:
                        err("regionprops",
                            f"ویژگی {prop} تصویر شدت I می‌خواهد")
                    vals = intensity[rows, cols]
                    if prop == "PixelValues":
                        d[prop] = vals.reshape(-1, 1)
                    elif prop == "MeanIntensity":
                        d[prop] = np.array([[vals.mean()]])
                    elif prop == "MaxIntensity":
                        d[prop] = np.array([[vals.max()]])
                    elif prop == "MinIntensity":
                        d[prop] = np.array([[vals.min()]])
                    elif prop == "WeightedCentroid":
                        d[prop] = np.array([[
                            float((x * vals).sum() / vals.sum())
                            if vals.sum() else cx,
                            float((y * vals).sum() / vals.sum())
                            if vals.sum() else cy]])
        if requested is not None:
            fields = requested
            dicts = [{k: d[k] for k in fields} for d in dicts]
        return StructArray(fields, [dicts])

    def help_text(signature, body, example):
        return f"{signature}\n{body}\nمثال: {example}"

    return {
        "bwboundaries": (bwboundaries, help_text(
            "[B, L, N, A] = bwboundaries(BW, conn, 'holes')",
            "ردیابی مرز اشیا و حفره‌ها: B سلول مختصات [row col] "
            "مرزهاست بی‌نقطهٔ تکراری، اشیا به ترتیب پویش "
            "ستون‌محور و حفره‌ها پس از آن؛ L ماتریس برچسب و N "
            "شمار اشیا و A مجاورت تنک والد-فرزند است. گزینه "
            "'noholes' مرز حفره‌ها را نمی‌آورد و conn برابر 8 "
            "پیش‌فرض است.",
            "[B, L, N, A] = bwboundaries([0 0 0; 0 1 0; "
            "0 0 0] > 0)"), (-1, 4), CAT),
        "bwlabel": (bwlabel, help_text(
            "[L, num] = bwlabel(BW, conn)",
            "برچسب‌گذاری مؤلفه‌های همبند با اتصال 8 (پیش‌فرض) "
            "یا 4؛ برچسب‌ها به ترتیب پویش ستون‌محور داده "
            "می‌شوند چنان‌که متلب و پس‌زمینه صفر است.",
            "[L, num] = bwlabel([0 0 1; 1 0 0])"), (-1, 2), CAT),
        "bwlabeln": (bwlabeln, help_text(
            "[L, num] = bwlabeln(BW, conn)",
            "برچسب‌گذاری مؤلفه‌های همبند دوبعدی یا سه‌بعدی به "
            "ترتیب پویش ستون‌محور؛ conn در دوبعدی 4 یا 8 و در "
            "سه‌بعدی 6 یا 18 یا 26 است.",
            "[L, n] = bwlabeln([1 0 0; 0 1 0] > 0, 4)"),
            (-1, 2), CAT),
        "bwconncomp": (bwconncomp, help_text(
            "CC = bwconncomp(BW, conn)",
            "مؤلفه‌های همبند به صورت ساختار Connectivity و "
            "ImageSize و NumObjects و PixelIdxList؛ اشیا به "
            "ترتیب پویش ستون‌محور و اندیس‌ها صعودی‌اند.",
            "CC = bwconncomp([0 0 1; 1 0 0])"), (-1, 1), CAT),
        "imhist": (imhist, help_text(
            "[counts, binLocations] = imhist(I, n)",
            "هیستوگرام تصویر خاکستری در n سطل (پیش‌فرض 256 و "
            "برای منطقی 2): مکان سطل‌ها تابع کلاس تصویر است، "
            "برای double روی [0,1] و uint8 روی [0,255] با "
            "مرکزهای linspace و پهنای سطل A/(n-1). دادهٔ "
            "double بیرون [0,1] در تراز روی بازهٔ خود داده "
            "سطل‌بندی می‌شود.",
            "[counts, loc] = imhist([0 0 1 1], 2)"),
            (-1, 2), CAT),
        "entropy": (entropy, help_text(
            "E = entropy(I)",
            "آنتروپی تصویر بر حسب بیت روی هیستوگرام 256 "
            "خانه‌ای imhist؛ تصویر نیم‌سیاه‌نیم‌سفید دقیقاً 1 "
            "و تصویر ثابت 0 است.",
            "E = entropy([0 1; 0 1])"), (1, 1), CAT),
        "histeq": (histeq, help_text(
            "[J, T] = histeq(I, n)  یا  histeq(I, hgram)",
            "یکسان‌سازی هیستوگرام با n سطح (پیش‌فرض 64) یا "
            "هیستوگرام هدف hgram: خروجی double در [0,1] و "
            "کلاس صحیح حفظ می‌شود و T بردار تبدیل 1 در 256 "
            "در [0,1] است. دادهٔ double بیرون [0,1] بازهٔ "
            "ورودی را نگه می‌دارد.",
            "J = histeq(reshape(0.1:0.1:0.9, 3, 3))"),
            (-1, 2), CAT),
        "imadjust": (imadjust, help_text(
            "J = imadjust(I, [low high], [bottom top], gamma)",
            "کشش کنتراست: بی‌بازهٔ ورودی، stretchlim(I) روی "
            "بازهٔ کلاس نگاشته می‌شود چنان‌که متلب؛ بازهٔ تهی "
            "[] پیش‌فرض مستند را می‌گیرد و تصویر رنگی کانال‌به‌"
            "کانال تنظیم می‌شود.",
            "J = imadjust(reshape(0.1:0.1:0.9, 3, 3))"),
            (-1, 1), CAT),
        "fspecial": (fspecial, help_text(
            "h = fspecial(type, parameters)",
            "هستهٔ همبستگی آماده: average و gaussian و sobel و "
            "prewitt و laplacian و log و unsharp و disk با "
            "وزن متناسب با مساحت پوشیدهٔ هر پیکسل و motion با "
            "هستهٔ خطی فاصلهٔ نزدیک‌ترین (len پیش‌فرض 9 و "
            "theta پیش‌فرض 0).",
            "h = fspecial('motion', 9, 0)"), (-1, 1), CAT),
        "imbinarize": (imbinarize, help_text(
            "BW = imbinarize(I, T)  یا  imbinarize(I, 'adaptive')",
            "دودویی‌کردن: بی‌آستانه یا با 'global' اوتسو، با "
            "T اسکالر یا ماتریس هم‌اندازه آستانهٔ محلی، و با "
            "'adaptive' آستانهٔ adaptthresh با گزینه‌های "
            "Sensitivity و ForegroundPolarity.",
            "BW = imbinarize([0 0.2; 0.8 1], 'adaptive')"),
            (-1, 1), CAT),
        "imgradient": (imgradient, help_text(
            "[Gmag, Gdir] = imgradient(I, method)  یا  "
            "imgradient(Gx, Gy)",
            "بزرگی و جهت گرادیان با sobel (پیش‌فرض) یا "
            "prewitt یا central یا intermediate یا roberts؛ "
            "جهت درجه و پادساعتگرد از محور x است.",
            "[G, D] = imgradient([0 1 2; 0 1 2; 0 1 2], "
            "'intermediate')"), (-1, 2), CAT),
        "imgradientxy": (imgradientxy, help_text(
            "[Gx, Gy] = imgradientxy(I, method)",
            "گرادیان جهت‌دار با sobel (پیش‌فرض) یا prewitt یا "
            "central (centraldiff هم) یا intermediate یا "
            "roberts با هسته‌های [1 0; 0 -1] و [0 1; -1 0]؛ "
            "لبه‌ها با تکرار پیکسل مرزی پر می‌شوند.",
            "[Gx, Gy] = imgradientxy([0 1; 2 3], 'roberts')"),
            (-1, 2), CAT),
        "imgaussfilt": (imgaussfilt, help_text(
            "J = imgaussfilt(I, sigma, 'Padding', 'symmetric')",
            "پالایش گاوسی جدایی‌پذیر؛ sigma پیش‌فرض 0.5 است "
            "چنان‌که متلب و اندازهٔ هسته و پد گزینه دارند.",
            "J = imgaussfilt([0 0 0; 0 1 0; 0 0 0])"),
            (-1, 1), CAT),
        "imnoise": (imnoise, help_text(
            "J = imnoise(I, 'gaussian', m, var)  یا  "
            "imnoise(I, 'localvar', V)",
            "افزودن نویز از جریان rng: گاوسی و نمک‌وفلفل و "
            "speckle و poisson و 'localvar' با واریانس محلی V "
            "هم‌اندازهٔ I؛ خروجی double در [0,1] بریده می‌شود.",
            "rng(7); J = imnoise(0.5*ones(3), 'localvar', "
            "0.01*ones(3))"), (-1, 1), CAT),
        "imdivide": (imdivide, help_text(
            "Z = imdivide(X, Y)",
            "تقسیم عنصری دو تصویر یا تصویر و اسکالر: تقسیم "
            "double بر صفر Inf و -Inf و NaN می‌دهد چنان‌که "
            "متلب و کلاس صحیح با اشباع و گردکردن حفظ می‌شود.",
            "Z = imdivide([1 -1 0], [0 0 0])"), (-1, 1), CAT),
        "imfilter": (imfilter, help_text(
            "B = imfilter(A, h, 'symmetric', 'conv')",
            "پالایش دوبعدی هر صفحه با هستهٔ h: همبستگی "
            "پیش‌فرض و 'conv' هسته را برمی‌گرداند؛ پد "
            "'symmetric' آینه‌ای بی‌تکرار پیکسل لبه است "
            "چنان‌که متلب و NaN منتشر می‌شود.",
            "B = imfilter(reshape(0:24, 5, 5)', ones(3)/9, "
            "'symmetric')"), (-1, 1), CAT),
        "imresize": (imresize, help_text(
            "J = imresize(I, scale, method, 'Antialiasing', tf)",
            "تغییر اندازه با نگاشت مرکز پیکسل: اندازهٔ خروجی "
            "ceil(scale*size) است؛ روش nearest یا bilinear "
            "(پیش‌فرض تراز) یا bicubic با هستهٔ مکعبی و "
            "ضدپلکانی هنگام کوچک‌کردن؛ گزینه‌های Method و "
            "Antialiasing و OutputSize و Scale هم هست.",
            "J = imresize(ones(4), 2, 'bicubic')"),
            (-1, 1), CAT),
        "imrotate": (imrotate, help_text(
            "J = imrotate(I, angle, method, 'crop')",
            "چرخش پادساعتگرد: 'loose' پیش‌فرض بوم را بزرگ "
            "می‌کند و 'crop' برش مرکزی چرخش loose به اندازهٔ "
            "ورودی است و جای خالی صفر می‌شود.",
            "J = imrotate([0 1 2; 3 4 5], 90, 'nearest', "
            "'crop')"), (-1, 1), CAT),
        "otsuthresh": (otsuthresh, help_text(
            "[level, effectiveness] = otsuthresh(counts)",
            "آستانهٔ اوتسو از شمارش هیستوگرام با میانگین "
            "سکوی بیشینه‌ها، پس graythresh با "
            "otsuthresh(imhist(I)) برابر است؛ effectiveness "
            "سهم واریانس بین‌رده‌ای است.",
            "level = otsuthresh([10 0 0 10])"), (1, 2), CAT),
        "graythresh": (graythresh, help_text(
            "[level, EM] = graythresh(I)",
            "آستانهٔ اوتسوی تصویر خاکستری روی هیستوگرام 256 "
            "خانه‌ای imhist با میانگین سکوی بیشینه‌ها.",
            "level = graythresh([0 0 1 1])"), (1, 2), CAT),
        "multithresh": (multithresh, help_text(
            "[thresh, metric] = multithresh(I, N)",
            "N آستانهٔ چندسطحی اوتسو روی هیستوگرام 256 "
            "خانه‌ای [0,1] با بهینه‌سازی دقیق و میانگین سکو "
            "برای N=2؛ metric سهم واریانس بین‌رده‌ای است.",
            "t = multithresh([zeros(4) 0.5*ones(4) ones(4)], 2)"),
            (-1, 2), CAT),
        "regionprops": (regionprops, help_text(
            "stats = regionprops(L, I, properties)",
            "ویژگی‌های هر ناحیه: Area و Centroid و "
            "BoundingBox و Perimeter (مسیر مرکز پیکسل‌های "
            "مرزی) و محورهای بیضی از گشتاور مرکزی نقطه‌ای و "
            "PixelIdxList صعودی و PixelList و ConvexArea و "
            "ConvexHull و ConvexImage و EulerNumber و "
            "Extrema و FilledArea و FilledImage و Image و "
            "SubarrayIdx و با تصویر شدت I ویژگی‌های "
            "WeightedCentroid و Mean/Max/MinIntensity و "
            "PixelValues؛ 'basic' و 'all' هم هست.",
            "stats = regionprops([1 1 0; 1 1 0; 0 0 2])"),
            (-1, 1), CAT),
        "wiener2": (wiener2, help_text(
            "[J, noise] = wiener2(I, [m n], noise)",
            "پالایهٔ وینر تطبیقی در همسایگی m در n (پیش‌فرض "
            "3 در 3) با پد آینه‌ای: خروجی mu + "
            "max(0, var-noise)/max(var, noise)*(I-mu) و noise "
            "داده‌نشده میانگین واریانس محلی است.",
            "[J, n] = wiener2(reshape(0:24, 5, 5)', [3 3])"),
            (-1, 2), CAT),
    }
