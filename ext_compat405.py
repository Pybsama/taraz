"""Plan-2 step 405 (Lane 1): colour defects D1-D2 of
fuzz402-fa.md (48/45418 elements mismatched before; the
fuzz402_colour.py harness is the witness).  No mr.py hook:
this module loads after ext_fuzz402 (ext_compat* sort last in
mr._load_extensions) and overrides colormap/colororder,
capturing the step-402 originals for the untargeted forms so
the interpreter colour state stays the single global mirror.

- D1 graphics-object forms: gca and axes return a handle
  object (mr.UIObject, kind "axes", handle semantics like the
  UI controls) whose ColorOrder/Colormap properties are live;
  colormap(ax,...) / colororder(ax,...) and the query forms
  colormap(ax) / colororder(ax) act on that axes, and a figure
  number (the house figure handle, as gcf returns) is accepted
  as target too.  Setting the current axes also syncs the
  step-402 global state, so colormap(gca,'jet'); x=colormap
  reads the jet map; a non-current axes keeps its own map and
  order without touching the global state.
- D2 named palettes and theme: colororder('gem') sets the
  exact R2025a gem triplets from the MathWorks colororder
  version-history table (nl.mathworks.com/help/matlab/ref/
  colororder.html, read 2026-12-25); color names, short names,
  hex codes and cell/string arrays of them follow the same
  page's documented table.  'glow' is documented as the dark
  theme default palette, but its exact RGB triplets are not
  published in any reachable MathWorks text (the palette table
  shows only a dots image; the docs point at orderedcolors in
  a live MATLAB).  Inventing values is refused: 'glow' raises
  an EvalError naming the gap, and the fuzz remainder is
  exactly those elements.  theme / theme('light'|'dark'|
  'auto') / theme(fig,style) keep the figure theme state and
  return a GraphicsTheme-shaped struct (Name, BaseColorStyle,
  per the MathWorks theme guide); the palette is not switched
  with the theme because that needs the unpublished glow
  values.  fliplightness inverts HSL lightness (L -> 1-L,
  hue and saturation kept) for Nx3 triplets and MxNx3
  truecolor arrays, uint8 preserved; MathWorks documents
  "inverting lightness while maintaining hue" but not the
  exact colour space, so the HSL choice is labelled, not
  claimed as MATLAB's algorithm.

Honest remainders: 'glow' values unpublished (above); the
pre-R2025a default ColorOrder that step 402 pinned stays the
untargeted default, so colororder('default') differs from
colororder('gem') by the documented R2025a gem revision;
axes Position defaults to the full figure [0 0 1 1] in this
textual rendering, not MATLAB's inset default; writing
ax.ColorOrder / ax.Colormap directly updates the axes
property but not the global colour state until the next
colormap/colororder call on that axes.
"""


def register(H):
    import colorsys

    np = H["np"]
    EvalError = H["EvalError"]
    text_of = H["text_of"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    StringArray = H["StringArray"]

    import mr as _mr
    ORIG = dict(_mr.BUILTINS)
    HELP = dict(_mr.BUILTIN_HELP)
    ARITY = dict(_mr.BUILTIN_ARITY)
    CATEGORY = {}
    for title, names in _mr._HELP_CATEGORIES:
        for name in names:
            CATEGORY[name] = title
    cat = "نمودار متنی"

    def entry(name, fn, note):
        help_text = HELP.get(name)
        help_text = help_text + "\n" + note if help_text else note
        return (fn, help_text, ARITY.get(name, (0, 1)),
                CATEGORY.get(name, cat))

    def err(msg):
        raise EvalError(msg)

    # R2025a gem, exact triplets from the MathWorks colororder
    # version-history table (see module docstring).
    GEM = np.array([
        [0.0660, 0.4430, 0.7450], [0.8660, 0.3290, 0.0000],
        [0.9290, 0.6940, 0.1250], [0.5210, 0.0860, 0.8190],
        [0.2310, 0.6660, 0.1960], [0.1840, 0.7450, 0.9370],
        [0.8190, 0.0150, 0.5450]])
    # Documented color names / short names (same page).
    COLOR_NAMES = {
        "red": [1, 0, 0], "r": [1, 0, 0],
        "green": [0, 1, 0], "g": [0, 1, 0],
        "blue": [0, 0, 1], "b": [0, 0, 1],
        "cyan": [0, 1, 1], "c": [0, 1, 1],
        "magenta": [1, 0, 1], "m": [1, 0, 1],
        "yellow": [1, 1, 0], "y": [1, 1, 0],
        "black": [0, 0, 0], "k": [0, 0, 0],
        "white": [1, 1, 1], "w": [1, 1, 1],
    }
    GENERATORS = ["parula", "turbo", "hsv", "hot", "cool",
                  "spring", "summer", "autumn", "winter", "gray",
                  "bone", "copper", "pink", "jet", "lines",
                  "colorcube", "prism", "flag", "white"]
    GLOW_MSG = ("colororder: 'glow' پالت پیش‌فرض تم تیره است، "
                "اما مقدارهای دقیق RGB آن در مستندات "
                "دسترس‌پذیر MathWorks منتشر نشده است؛ "
                "عدد ساخته نمی‌شود")

    # ---------------------------------------------------- state
    def state(it):
        st = getattr(it, "_axes405_state", None)
        if st is None:
            st = {"current": None, "theme": "light",
                  "theme_mode": "auto"}
            it._axes405_state = st
        return st

    def new_axes(it):
        ORIG["gcf"](it, [])  # ensure a current figure exists
        ax = _mr.UIObject("axes", {
            "ColorOrder": ORIG["colororder"](it, []),
            "Colormap": ORIG["colormap"](it, []),
            "Position": [0.0, 0.0, 1.0, 1.0],
            "Tag": "", "Visible": "on"})
        return ax

    def current_axes(it):
        st = state(it)
        ax = st["current"]
        if ax is None or not ax.valid:
            ax = new_axes(it)
            st["current"] = ax
        return ax

    def sync_current(it):
        ax = state(it)["current"]
        if ax is not None and ax.valid:
            ax.props["ColorOrder"] = ORIG["colororder"](it, [])
            ax.props["Colormap"] = ORIG["colormap"](it, [])

    def is_axes(v):
        return isinstance(v, _mr.UIObject) and v.kind == "axes"

    def figure_target(it, v):
        """Figure number when v is a house figure handle."""
        if type(v) is np.ndarray and v.size == 1 \
                and v.dtype.kind in "iuf" \
                and not np.iscomplexobj(v):
            n = float(v.ravel()[0])
            if n == int(n) and int(n) in getattr(it, "figures", {}):
                return int(n)
        return None

    def is_target(it, v):
        return is_axes(v) or figure_target(it, v) is not None

    def as_map(name, v):
        try:
            a = np.asarray(H["as_array"](v))
        except Exception:
            err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if a.dtype == np.uint8:
            a = a.astype(float) / 255.0
        else:
            try:
                a = a.astype(float)
            except Exception:
                err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if a.ndim != 2 or a.shape[1] != 3 or a.shape[0] == 0:
            err(f"{name}: نقشهٔ رنگ ماتریس سه‌ستونی است")
        if not np.isfinite(a).all() or (a < 0).any() \
                or (a > 1).any():
            err(f"{name}: شدت رنگ در [0,1] است")
        return a

    # ------------------------------------------------ gca / axes
    def gca(it, args):
        if args:
            err("gca ورودی نمی‌گیرد")
        return current_axes(it)

    def axes(it, args):
        args = list(args)
        if args and figure_target(it, args[0]) is not None:
            number = figure_target(it, args.pop(0))
            ORIG["figure"](it, [np.array([[float(number)]])])
        elif args and type(args[0]) is np.ndarray \
                and args[0].size == 1 \
                and text_of(args[0]) is None:
            # axes(fig) for a figure number not yet created
            try:
                n = float(np.asarray(args[0], dtype=float)
                          .ravel()[0])
            except Exception:
                err("axes: axes یا axes(fig) یا "
                    "axes('Position',[x y w h])")
            if n != int(n) or n < 1:
                err("axes: شمارهٔ شکل عدد صحیح مثبت است")
            ORIG["figure"](it, [np.array([[n]])])
            args.pop(0)
        position = None
        while args:
            key = text_of(args[0]) if args else None
            if key is None or key.strip().lower() != "position" \
                    or len(args) < 2:
                err("axes: فقط 'Position' از جفت‌های نام‌مقدار "
                    "پشتیبانی می‌شود")
            try:
                vec = np.asarray(H["as_array"](args[1]),
                                 dtype=float).ravel()
            except Exception:
                err("axes: Position بردار [x y w h] است")
            if vec.size != 4 or not np.isfinite(vec).all() \
                    or vec[2] <= 0 or vec[3] <= 0:
                err("axes: Position بردار [x y w h] با w و h "
                    "مثبت است")
            position = [float(v) for v in vec]
            args = args[2:]
        ax = new_axes(it)
        if position is not None:
            ax.props["Position"] = position
        state(it)["current"] = ax
        return ax

    # -------------------------------------------------- colormap
    def map_spec(it, spec, current_len):
        name = text_of(spec)
        if name is not None:
            key = name.strip().lower()
            if key == "default":
                return ORIG["parula"](it, [np.array([[256.0]])])
            if key in GENERATORS:
                return ORIG[key](
                    it, [np.array([[float(current_len)]])])
            err(f"colormap: نام ناشناخته {name}")
        return as_map("colormap", spec)

    def colormap(it, args):
        if not args:
            out = ORIG["colormap"](it, [])
            sync_current(it)
            return out
        if len(args) == 1 and not is_target(it, args[0]):
            out = ORIG["colormap"](it, args)
            sync_current(it)
            return out
        if len(args) > 2 or not is_target(it, args[0]):
            err("colormap: colormap یا colormap(map) یا "
                "colormap(ax) یا colormap(ax,map)")
        target = args[0]
        if is_axes(target):
            if not target.valid:
                err("colormap: محور حذف‌شده است")
            if len(args) == 1:
                return as_map("colormap",
                              target.props["Colormap"]).copy()
            cmap = map_spec(it, args[1],
                            len(target.props["Colormap"]))
            target.props["Colormap"] = cmap.copy()
            if target is state(it)["current"]:
                ORIG["colormap"](it, [cmap])
            return cmap.copy()
        # figure target: the global state is the figure's map
        if len(args) == 1:
            return ORIG["colormap"](it, [])
        cmap = map_spec(it, args[1],
                        len(ORIG["colormap"](it, [])))
        ORIG["colormap"](it, [cmap])
        sync_current(it)
        return cmap.copy()

    # ------------------------------------------------ colororder
    def one_colour(text):
        key = text.strip().lower()
        if key in COLOR_NAMES:
            return COLOR_NAMES[key]
        if key.startswith("#"):
            digits = key[1:]
            if len(digits) == 3 and all(
                    c in "0123456789abcdef" for c in digits):
                return [int(c * 2, 16) / 255 for c in digits]
            if len(digits) == 6 and all(
                    c in "0123456789abcdef" for c in digits):
                return [int(digits[i:i + 2], 16) / 255
                        for i in (0, 2, 4)]
        return None

    def order_spec(spec):
        """Palette matrix for a colororder spec, or None for
        'default' (delegated, pinned pre-R2025a values)."""
        name = text_of(spec)
        if name is not None:
            key = name.strip().lower()
            if key == "default":
                return None
            if key == "gem":
                return GEM.copy()
            if key == "glow":
                err(GLOW_MSG)
            row = one_colour(name)
            if row is not None:
                return np.array([row], float)
            err(f"colororder: پالت ناشناخته {name}")
        if isinstance(spec, (CellArray, StringArray)):
            rows, cols = spec.shape
            items = [spec.data[i][j] for j in range(cols)
                     for i in range(rows)]
            out = []
            for item in items:
                text = text_of(item)
                row = one_colour(text) if text is not None \
                    else None
                if row is None:
                    err("colororder: سلول نام رنگ یا کد "
                        "هگزادسیمال می‌خواهد")
                out.append(row)
            if not out:
                err("colororder: پالت تهی نمی‌شود")
            return np.array(out, float)
        return as_map("colororder", spec)

    def colororder(it, args):
        if not args:
            out = ORIG["colororder"](it, [])
            sync_current(it)
            return out
        if len(args) > 2 or (len(args) == 2
                             and not is_target(it, args[0])):
            err("colororder: colororder یا colororder(c) یا "
                "colororder(ax) یا colororder(ax,c)")
        if len(args) == 1 and is_target(it, args[0]):
            target = args[0]
            if is_axes(target):
                if not target.valid:
                    err("colororder: محور حذف‌شده است")
                return as_map(
                    "colororder",
                    target.props["ColorOrder"]).copy()
            return ORIG["colororder"](it, [])
        spec = args[-1]
        target = args[0] if len(args) == 2 else None
        palette = order_spec(spec)
        if palette is None:  # 'default'
            if target is None or not is_axes(target):
                out = ORIG["colororder"](it, [spec])
                sync_current(it)
                return out
            palette = ORIG["colororder"](it, [spec])
            sync_current(it)
            target.props["ColorOrder"] = palette.copy()
            return palette.copy()
        if target is None or not is_axes(target):
            out = ORIG["colororder"](it, [palette])
            sync_current(it)
            return out
        if not target.valid:
            err("colororder: محور حذف‌شده است")
        target.props["ColorOrder"] = palette.copy()
        if target is state(it)["current"]:
            ORIG["colororder"](it, [palette])
        return palette.copy()

    # ----------------------------------------------------- theme
    def theme_struct(it):
        style = state(it)["theme"]
        name = "Dark Theme" if style == "dark" else "Light Theme"
        return StructArray(
            ["Name", "BaseColorStyle"],
            [[{"Name": name, "BaseColorStyle": style}]])

    def theme(it, args):
        if not args:
            return theme_struct(it)
        if len(args) > 2:
            err("theme: theme یا theme('dark') یا "
                "theme(fig,'dark')")
        style = None
        if len(args) == 1:
            if is_target(it, args[0]) or (
                    isinstance(args[0], _mr.UIObject)
                    and args[0].kind == "uifigure"):
                return theme_struct(it)
            style = args[0]
        else:
            if not is_target(it, args[0]) and not (
                    isinstance(args[0], _mr.UIObject)
                    and args[0].kind == "uifigure"):
                err("theme: هدف شکل یا محور است")
            style = args[1]
        if isinstance(style, StructArray) \
                and "BaseColorStyle" in style.fields:
            style = style.data[0][0]["BaseColorStyle"]
        name = text_of(style)
        if name is None or name.strip().lower() not in (
                "light", "dark", "auto"):
            err("theme: تم یکی از 'light' و 'dark' و 'auto' است")
        key = name.strip().lower()
        st = state(it)
        st["theme_mode"] = key
        # 'auto' follows the desktop in MATLAB; Taraz has no
        # desktop theme, so the effective style stays light
        # unless a manual style was set before.
        st["theme"] = "light" if key == "auto" else key
        return theme_struct(it)

    # ---------------------------------------------- fliplightness
    def fliplightness(it, args):
        if len(args) != 1:
            err("fliplightness: fliplightness(rgb)")
        try:
            a = np.asarray(H["as_array"](args[0]))
        except Exception:
            err("fliplightness: ماتریس Nx3 یا آرایهٔ "
                "MxNx3 می‌خواهد")
        if a.dtype == np.uint8:
            work = a.astype(float) / 255.0
            kind = "uint8"
        elif a.dtype == np.float32:
            work = a.astype(float)
            kind = "single"
        else:
            try:
                work = a.astype(float)
            except Exception:
                err("fliplightness: ماتریس Nx3 یا آرایهٔ "
                    "MxNx3 می‌خواهد")
            kind = "double"
        if work.ndim not in (2, 3) or work.shape[-1] != 3 \
                or work.size == 0:
            err("fliplightness: ماتریس Nx3 یا آرایهٔ "
                "MxNx3 می‌خواهد")
        if not np.isfinite(work).all() or (work < 0).any() \
                or (work > 1).any():
            err("fliplightness: شدت رنگ در [0,1] است")
        flat = work.reshape(-1, 3)
        out = np.empty_like(flat)
        for i, (r, g, b) in enumerate(flat):
            h, lightness, s = colorsys.rgb_to_hls(r, g, b)
            out[i] = colorsys.hls_to_rgb(h, 1.0 - lightness, s)
        out = np.clip(out, 0.0, 1.0).reshape(work.shape)
        if kind == "uint8":
            return np.round(out * 255).astype(np.uint8)
        if kind == "single":
            return out.astype(np.float32)
        return out

    return {
        "gca": (gca,
                "ax = gca\nمحور جاری را برمی‌گرداند و اگر شکلی "
                "نباشد می‌سازد؛ دستهٔ محور با ویژگی‌های "
                "ColorOrder و Colormap و Position است.\n"
                "مثال: ax = gca; colormap(ax,'jet')",
                (0, 1), cat),
        "axes": (axes,
                 "ax = axes  یا  ax = axes(fig)  یا  "
                 "ax = axes('Position',[x y w h])\nمحور تازه "
                 "می‌سازد و جاری‌اش می‌کند؛ Position پیش‌فرض در "
                 "تراز [0 0 1 1] است.\nمثال: ax = axes",
                 (0, 1), cat),
        "colormap": entry(
            "colormap", colormap,
            "صورت هدف‌دار نیز هست: colormap(ax,'jet') و "
            "cmap = colormap(ax) و هدف شکل؛ نقشهٔ محور جاری "
            "با حالت سراسری همگام می‌ماند."),
        "colororder": entry(
            "colororder", colororder,
            "صورت هدف‌دار colororder(ax,c) و پالت 'gem' با "
            "مقدارهای دقیق R2025a و نام رنگ و کد هگزادسیمال و "
            "سلول آن‌ها نیز هست؛ 'glow' چون مقدار دقیقش منتشر "
            "نشده خطا می‌دهد و عدد ساخته نمی‌شود."),
        "theme": (theme,
                  "gt = theme  یا  theme('dark')  یا  "
                  "theme(fig,'dark')\nتم گرافیکی شکل را می‌خواند "
                  "یا می‌نشاند ('light' و 'dark' و 'auto') و "
                  "ساختاری با Name و BaseColorStyle برمی‌گرداند؛ "
                  "پالت با تم عوض نمی‌شود، چون مقدار دقیق "
                  "'glow' منتشر نشده است.\n"
                  "مثال: theme('dark'); gt = theme",
                  (0, 1), cat),
        "fliplightness": (
            fliplightness,
            "rgb2 = fliplightness(rgb)\nروشنایی HSL هر رنگ را "
            "وارونه می‌کند (L به 1-L) و رنگ‌مایه و اشباع را نگه "
            "می‌دارد؛ ماتریس Nx3 و آرایهٔ MxNx3 و uint8 "
            "می‌گیرد. الگوریتم دقیق متلب مستند نیست.\n"
            "مثال: fliplightness([1 0 0])",
            (1, 1), cat),
    }
