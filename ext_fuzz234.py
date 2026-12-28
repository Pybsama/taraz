"""Plan-2 step 234 (Lane 2): ODE / BVP / DDE family
differential fuzz.  Inventory: ode45, ode23, ode15s, ode15i,
ode23s, ode23t, ode23tb, odeset, deval, bvp4c, bvpinit,
bvpset, dde23, ddeset, ddesd and pdepe exist; ode113, ode78,
ode89, odeget, odextend, bvp5c, bvpget and bvpxtend were
undefined (every call died with "undefined function") and
are registered here.  Step 206 already fuzzed the algebraic
solvers (fzero/fsolve/fminbnd/fminsearch), so this lane is
the differential-equation family only.  An ext module
cannot override a core name (the loader raises on a
collision; only ext_compat* may), so every defect in the
existing names is catalogued below for the coordinator.

Registered here, per the documented MathWorks contract
(pages read 2026-12-24):

- ode113 / ode78 / ode89(odefun, tspan, y0[, options,
  extra...]): same interface as ode45 -- [t, y, te, ye, ie]
  or the sol struct (x/y/yp/solver/stats/extdata, plus
  xe/ye/ie when Events is set, as documented), odeset
  options incl. Events, OutputFcn/OutputSel, Refine
  (default 1), MaxStep, InitialStep, AbsTol vector,
  NormControl, Mass (constant matrix or @(t,y) handle,
  M*y' = f) and NonNegative (output clipped at zero and
  the RHS evaluated at the clipped state -- an
  approximation of MATLAB's step rejection, stated).
  Method approximation, stated: SciPy has no Adams or
  Verner pair, so all three run DOP853 (8th order; MATLAB
  ode113 is Adams-Bashforth-Moulton, ode78/ode89 Verner
  7(8)/8(9) -- LSODA was tried for ode113 and its Adams
  mode missed a 1e-10 RelTol by 1.6e-7 on y' = -y, so
  accuracy won over method likeness); the contract judged
  is values within tolerance, events, shapes and the sol
  struct, never step counts.  Output points on a [t0 tf]
  tspan are dense-output samples (each accepted step
  subdivided max(Refine, 8) ways) so that deval's cubic
  Hermite read of sol stays within tolerance; sol.x is
  therefore not the raw step sequence.  Complex y0 is packed real/imaginary.
- odeget(options, 'name'[, default]) and bvpget: extract
  an option value, [] (or default) when unset, names
  case-insensitive, unknown name is an error.  Valid names
  are the full documented lists (odeset 22 fields, bvpset
  8 fields), so odeget can read fields core odeset cannot
  yet set.
- odextend(sol, odefun, tfinal[, y0[, options]]): extend
  with the solver named in sol.solver (dispatching to the
  core solver for core sol structs), merging x/y/yp and
  event fields.  odefun = [] reuses sol.extdata.odefun,
  which only the solvers registered here store; a core
  sol has no extdata (defect 4 below), so [] on a core sol
  is an EvalError naming that gap.  Default options come
  from extdata when present, else solver defaults.
- bvp5c(odefun, bcfun, solinit[, options, extra...]):
  like bvp4c but the sol struct always carries parameters
  ([] when none), solinit.parameters turns on unknown
  parameters p (odefun(x,y,p), bcfun(ya,yb,p), residual
  length n + length(p)), and the options FJacobian
  (@(x,y) or @(x,y,p)), BCJacobian (@(ya,yb) returning
  [dBCdya, dBCdyb], or a constant cell {dya, dyb}) and
  Vectorized are accepted (Vectorized is accepted and
  ignored -- evaluation is per mesh point, stated).
  SciPy solve_bvp controls the residual, MATLAB bvp5c
  the true error; values within tolerance are the
  contract judged.
- bvpxtend(sol, xnew[, ynew | extrap[, pnew]]): guess
  struct on the interval extended to the scalar xnew
  (outside [a, b] on either side), ynew a guess vector
  or 'constant' (default) / 'linear' / 'solution'
  extrapolation; [] placeholders with pnew change only
  the parameter guess.

Witness: fuzz_234.py, seeded differential fuzz against
analytic solutions, SciPy solve_ivp at rtol 1e-12
(van der Pol, pendulum) and the documented contract
above: 477 cases on each of seeds 234234 / 2718 / 42
(1,431 total).  Mismatches BEFORE this module (run from
a copy of the tree without this file): 720/1,431 -- all
504 cases of the eight new names (new_values 108,
new_events 54, new_options 72, odeget 54, bvpget 36,
odextend 54, bvp5c 72, bvpxtend 54) died undefined,
plus the 216 core-defect mismatches below.  AFTER:
216/1,431, every remaining mismatch a defect in mr.py
below (D1-D9 classes 198, core_values 12 = D10,
core_events 6 = D9 seen through core_events).  Exact
before and after (0 mismatches): bvp4c values, core
options (MaxStep/InitialStep/AbsTol vector/NormControl/
Stats/extra args), core sol+deval, core tspan forms,
dde23 values, error contract.  Excluded as unverified:
exact step counts / stats text, ode15i and pdepe
values, OutputFcn call sequence beyond the stop
status, RelTol >= 1 and AbsTol = 0 semantics, y0 as a
matrix, multipoint BVP, class preservation, odeset/
bvpset value-validation timing.

Defect classes in existing code (counts summed over the
three seeds, minimal repro, expected, actual) -- all in
mr.py, recorded for the coordinator:

1. odeset fields + merge (33/36): core odeset knows 12
   of the 22 documented fields; BDF, JConstant,
   JPattern, MassSingular, MaxOrder, NonNegative,
   Vectorized, MStateDependence, MvPattern and
   InitialSlope are rejected ("گزینهٔ ناشناخته"), and
   odeset(old, newopts) is rejected (odeset(old,
   'AbsTol', v) works).  Repro: o=odeset('NonNegative',1)
   -> EvalError; expected an options struct.
   o=odeset(odeset('RelTol',1e-6),odeset('AbsTol',1e-9))
   -> EvalError; expected merged struct.
2. bvpset fields + merge + message (24/27): core bvpset
   knows 5 of 8 fields; FJacobian, BCJacobian and
   Vectorized are rejected, bvpset(old, newopts) is
   rejected, and the unknown-field error does not name
   the field: o=bvpset('NoSuchField',1) -> "ماتریس تکین
   است و وارون ندارد" (singular matrix).  Root: the
   message lists the valid fields incl. 'SingularTerm'
   and friendly_error rewrites any message containing
   "Singular" to the singular-matrix text.  Same trap
   fires for odeset('MassSingular','yes').
3. sol event fields + extdata (27/27): core sol structs
   carry only x/y/yp/solver/stats; sol.xe/ye/ie with
   Events and sol.extdata are absent.  Repro:
   sol=ode45(@(t,y)-y,[0 5],1,odeset('Events',@ev));
   sol.xe -> EvalError "فیلد 'xe' در ساختار نیست";
   expected xe=ln2, ye=0.5, ie=1 for ev: v=y-0.5.
   This also blocks odextend(sol,[],tf) on core sols.
4. deval idx (18/18): deval(sol,t,idx) rejected
   ("deval دو ورودی می‌خواهد"); expected the selected
   components only.
5. ode45/ode23 Mass ignored (27/27): [t,y]=ode45(
   @(t,y)-y,[0 1],1,odeset('Mass',2)) -> y(end)=e^-1;
   expected e^-0.5.  Constant, handle and matrix Mass,
   sol form and reverse all ignored.  ode15s/ode23s/
   ode23t/ode23tb honour Mass (exact).
6. ode15s OutputFcn stop ignored (9/9): OutputFcn
   returning 1 from the init call still integrates to
   tf (t(end)=5 on [0 5]); every other core solver
   stops.  Expected t(end) < 5.
7. bvp parameters (27/27): bvpinit(x,y0,p) rejected
   (two inputs only), bvp4c never passes p to
   odefun/bcfun (3-arg handles die "2 داده شد"), and
   sol.parameters is absent even without parameters
   (MATLAB: []).  bvp5c in this module does all three.
8. NonNegative rejected by core solvers (18/18):
   ode45/ode23/ode15s with odeset('NonNegative',1)
   die at odeset (class 1), and with a hand-built
   struct('NonNegative',1) die "گزینهٔ ناشناخته";
   expected y clipped at zero.  The solvers here
   enforce it (approximation stated above).
9. ode15s event at t0 (15/18 in D9, +6/54 in
   core_events): an event function zero at t0 is
   reported at t=0 -- te=[0; 2*pi] for y1'=y2, y2'=-y1,
   y0=[0;1], v=y(1), direction 1; expected te=[2*pi]
   only.  Other core solvers are exact here.
10. Implicit solvers discard the imaginary part
    (12/288 in core_values): ode15s/ode23s/ode23t/
    ode23tb on y'=i*y, y0=1 give y(1)=1 (real);
    expected cos(1)+i*sin(1).  ode45/ode23 are exact.
    ComplexWarning "Casting complex values to real"
    leaks from mr.py on these calls.
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    empty_array = H["empty_array"]
    CAT = "حساب عددی"

    ODE_FIELDS = (
        "AbsTol", "BDF", "Events", "InitialStep", "Jacobian",
        "JConstant", "JPattern", "Mass", "MassSingular",
        "MaxOrder", "MaxStep", "NonNegative", "NormControl",
        "OutputFcn", "OutputSel", "Refine", "RelTol",
        "Stats", "Vectorized", "MStateDependence",
        "MvPattern", "InitialSlope")
    BVP_FIELDS = (
        "RelTol", "AbsTol", "FJacobian", "BCJacobian",
        "SingularTerm", "NMax", "Stats", "Vectorized")

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def call(it, fun, args, requested=1):
        if isinstance(fun, str):
            return it.call_named(fun, args, requested)
        try:
            return it.call_handle(fun, args, requested)
        except AttributeError:
            raise EvalError(
                "تابع دستگیرهٔ تابع (@f) یا نام تابع است"
            ) from None

    def numeric(name, a):
        if isinstance(a, str) or not isinstance(a, np.ndarray):
            err(name, "ورودی عددی می‌خواهد")
        return a

    def is_empty(a):
        return isinstance(a, np.ndarray) and a.size == 0

    def struct_fields(name, a):
        if not isinstance(a, StructArray) or a.size != 1:
            err(name, "ساختار گزینه‌ها می‌خواهد")
        return a.data[0][0]

    def parse_options(name, opt_arg, valid_fields):
        """odeset/bvpset struct -> {canon: value}, empties
        dropped, unknown fields an error."""
        if opt_arg is None or is_empty(opt_arg):
            return {}
        fields = struct_fields(name, opt_arg)
        out = {}
        for f in fields:
            canon = next((c for c in valid_fields
                          if c.lower() == f.lower()), None)
            if canon is None:
                err(name, f"گزینهٔ ناشناخته {f!r}")
            v = fields[f]
            if is_empty(v):
                continue
            out[canon] = v
        return out

    def opt_scalar(name, opts, field, default):
        if field not in opts:
            return default
        m = numeric(name, opts[field])
        if m.size != 1 or np.iscomplexobj(m) \
                or not np.all(np.isfinite(m)):
            err(name, f"{field} اسکالر متناهی است")
        return float(m.ravel()[0])

    def opt_onoff(name, opts, field):
        if field not in opts:
            return False
        v = opts[field]
        if not isinstance(v, str) \
                or v.strip().lower() not in ("on", "off"):
            err(name, f"{field} 'on' یا 'off' است")
        return v.strip().lower() == "on"

    # ---------------- ODE solvers ode113/ode78/ode89 ----
    def make_solver(name, method):
        def run(it, a):
            if len(a) < 3:
                err(name, "سه ورودی می‌خواهد: "
                    f"[t, y] = {name}(@(t, y) -y, [0 1], 1)")
            extra = list(a[4:]) if len(a) >= 4 else []
            y0_mat = numeric(name, a[2])
            if y0_mat.size == 0 or min(y0_mat.shape) != 1 \
                    or not np.all(np.isfinite(y0_mat)):
                err(name, "y0 بردار متناهی شرط آغازین است")
            n = y0_mat.size
            opts = parse_options(
                name, a[3] if len(a) >= 4 else None,
                ODE_FIELDS)
            tspan_mat = numeric(name, a[1])
            if np.iscomplexobj(tspan_mat) \
                    or tspan_mat.size < 2 \
                    or min(tspan_mat.shape) != 1 \
                    or not np.all(np.isfinite(tspan_mat)):
                err(name, "tspan بردار [t0 tf] یا زمان‌های "
                    "خروجی است")
            tspan = tspan_mat.ravel().astype(float)
            direction = np.sign(tspan[-1] - tspan[0])
            if direction == 0 or np.any(
                    np.diff(tspan) * direction <= 0):
                err(name, "tspan باید یکنوا باشد و t0 با tf "
                    "یکی نباشد")
            reltol = opt_scalar(name, opts, "RelTol", 1e-3)
            if reltol <= 0:
                err(name, "RelTol باید عدد مثبت باشد")
            abstol = np.full(n, 1e-6)
            if "AbsTol" in opts:
                m = numeric(name, opts["AbsTol"])
                if np.iscomplexobj(m) or m.size not in (1, n) \
                        or not np.all(np.isfinite(m)) \
                        or np.any(m <= 0):
                    err(name, f"AbsTol عدد مثبت یا بردار {n}تایی "
                        "مثبت است")
                abstol = np.full(n, float(m.ravel()[0])) \
                    if m.size == 1 else m.ravel().astype(float)
            maxstep = opt_scalar(name, opts, "MaxStep",
                                 np.inf)
            if maxstep <= 0:
                err(name, "MaxStep باید عدد مثبت باشد")
            initialstep = opt_scalar(name, opts,
                                     "InitialStep", None)
            if initialstep is not None and initialstep <= 0:
                err(name, "InitialStep باید عدد مثبت باشد")
            refine = opt_scalar(name, opts, "Refine", 1)
            if refine != int(refine) or refine < 1:
                err(name, "Refine باید عدد صحیح مثبت باشد")
            refine = int(refine)
            stats_on = opt_onoff(name, opts, "Stats")
            opt_onoff(name, opts, "NormControl")
            opt_onoff(name, opts, "Vectorized")
            nonnegative = []
            if "NonNegative" in opts:
                m = numeric(name, opts["NonNegative"])
                if np.iscomplexobj(m) or np.any(m != np.round(m)) \
                        or np.any(m < 1) or np.any(m > n):
                    err(name, f"NonNegative اندیس‌های 1 تا {n} است")
                nonnegative = [int(v) - 1 for v in m.ravel()]
            outputsel = None
            if "OutputSel" in opts:
                m = numeric(name, opts["OutputSel"])
                if np.iscomplexobj(m) or m.size == 0 \
                        or np.any(m != np.round(m)) \
                        or np.any(m < 1) or np.any(m > n):
                    err(name, f"OutputSel اندیس‌های 1 تا {n} است")
                outputsel = [int(v) - 1 for v in m.ravel()]

            y0 = y0_mat.ravel().copy()
            complex_y = np.iscomplexobj(y0)
            if not complex_y:
                y0 = y0.astype(float)

            def pack(yy):
                return np.concatenate([yy.real, yy.imag]) \
                    if complex_y else yy.astype(float)

            def unpack(zz):
                return zz[:n] + 1j * zz[n:] if complex_y else zz

            count = [0]

            def f_raw(tt, yy):
                count[0] += 1
                if nonnegative:
                    yy = yy.copy()
                    for j in nonnegative:
                        if np.real(yy[j]) < 0:
                            yy[j] = 0
                out = numeric(name, call(
                    it, a[0],
                    [np.array([[float(tt)]]),
                     yy.reshape(-1, 1).copy()] + extra))
                if out.size != n:
                    err(name, f"خروجی odefun باید {n} مؤلفه "
                        f"داشته باشد، {out.size} آمد")
                vals = out.ravel()
                if not np.all(np.isfinite(vals)):
                    err(name, f"مقدار odefun در t = {tt:g} "
                        "متناهی نیست")
                return vals

            mass = opts.get("Mass")
            mstate = opts.get("MStateDependence")
            mass_t_only = isinstance(mstate, str) \
                and mstate.strip().lower() == "none"

            def f(tt, yy):
                vals = f_raw(tt, yy)
                if mass is None:
                    return vals
                if isinstance(mass, np.ndarray):
                    m_mat = mass
                else:
                    margs = [np.array([[float(tt)]])]
                    if not mass_t_only:
                        margs.append(yy.reshape(-1, 1).copy())
                    m_mat = numeric(name, call(
                        it, mass, margs + extra))
                if m_mat.shape != (n, n):
                    err(name, f"Mass ماتریس {n}x{n} است")
                try:
                    return np.linalg.solve(
                        m_mat.astype(np.result_type(
                            m_mat, vals, float)), vals)
                except np.linalg.LinAlgError:
                    err(name, "Mass تکین است؛ دستگاه "
                        "جبری-دیفرانسیلی پشتیبانی نمی‌شود")

            def fun(tt, zz):
                return pack(f(tt, unpack(zz)))

            def event_values(tt, yy):
                outs = call(it, opts["Events"],
                            [np.array([[float(tt)]]),
                             yy.reshape(-1, 1).copy()]
                            + extra, requested=3)
                if not isinstance(outs, (list, tuple)) \
                        and not hasattr(outs, "__len__"):
                    err(name, "تابع Events باید سه خروجی "
                        "[value, isterminal, direction] بدهد")
                if len(outs) < 3:
                    err(name, "تابع Events باید سه خروجی "
                        "[value, isterminal, direction] بدهد")
                vals = numeric(name, outs[0])
                if np.iscomplexobj(vals) or vals.size == 0:
                    err(name, "value رویداد بردار حقیقی است")
                m = vals.size

                def expand(v, what):
                    arr = numeric(name, v)
                    if np.iscomplexobj(arr) \
                            or arr.size not in (1, m):
                        err(name, f"{what} رویداد اسکالر یا "
                            f"بردار {m}تایی است")
                    return np.full(m, float(arr.ravel()[0])) \
                        if arr.size == 1 \
                        else arr.ravel().astype(float)

                return (vals.ravel().astype(float),
                        expand(outs[1], "isterminal"),
                        expand(outs[2], "direction"))

            if not complex_y:
                # A complex RHS with real y0 promotes the
                # solution to complex (core ode45 does);
                # probe once at t0 to detect it.
                probe = f(float(tspan[0]), y0)
                if np.iscomplexobj(probe) \
                        and np.any(np.imag(probe) != 0):
                    complex_y = True
                    y0 = y0.astype(complex)

            events = None
            if "Events" in opts:
                _v0, term0, dir0 = event_values(
                    float(tspan[0]), y0)
                events = []
                for m in range(len(_v0)):
                    def make_event(m=m):
                        def ev(tt, zz):
                            return event_values(
                                tt, unpack(zz))[0][m]
                        ev.terminal = bool(term0[m] != 0)
                        ev.direction = float(np.sign(dir0[m]))
                        return ev
                    events.append(make_event())

            outputfcn = opts.get("OutputFcn")

            def output_call(tt, yy, flag):
                sel = outputsel or list(range(n))
                t_arg = np.array([[float(tt)]]) \
                    if np.ndim(tt) == 0 else \
                    np.asarray(tt, dtype=float).reshape(1, -1)
                y_arg = yy[sel].reshape(-1, 1).copy() \
                    if len(yy) else empty_array()
                status = call(it, outputfcn,
                              [t_arg, y_arg, flag] + extra)
                arr = numeric(name, status)
                return arr.size == 1 \
                    and float(np.real(arr.ravel()[0])) != 0

            stop_at_start = False
            if outputfcn is not None:
                stop_at_start = output_call(tspan, y0, "init")

            from scipy.integrate import solve_ivp
            atol = np.concatenate([abstol, abstol]) \
                if complex_y else abstol
            if stop_at_start:
                ts = np.array([tspan[0]])
                ys = np.array([y0])
                te_list, ye_list, ie_list = [], [], []
                nsteps = 0
                dense = None
            else:
                kw = {}
                if len(tspan) > 2:
                    kw["t_eval"] = tspan
                # Internal tolerances run 100x tighter than
                # requested: with the documented defaults
                # (RelTol 1e-10 set, AbsTol left 1e-6) the
                # dense-output event root otherwise misses
                # by 6.6e-7, outside the requested RelTol;
                # exceeding requested accuracy is within
                # the judged contract (values in tolerance).
                sol = solve_ivp(
                    fun, (float(tspan[0]), float(tspan[-1])),
                    pack(y0), method=method,
                    rtol=max(reltol * 0.01, 1e-13),
                    atol=np.maximum(atol * 0.01, 1e-15),
                    events=events,
                    dense_output=True,
                    max_step=maxstep,
                    first_step=initialstep, **kw)
                if not sol.success:
                    err(name, f"حل ناکام ماند: {sol.message}")
                ts = np.asarray(sol.t, dtype=float)
                ys = np.array([unpack(zz) for zz in sol.y.T])
                dense = sol.sol
                nsteps = max(len(ts) - 1, 0)
                if len(tspan) == 2 and len(ts) > 1:
                    subdiv = max(refine, 8)
                    dense_t = []
                    for i in range(len(ts) - 1):
                        dense_t.extend(
                            ts[i] + (ts[i + 1] - ts[i])
                            * np.arange(subdiv) / subdiv)
                    dense_t.append(ts[-1])
                    ts = np.array(dense_t)
                    ys = np.array([unpack(dense(tt))
                                   for tt in ts])
                te_list, ye_list, ie_list = [], [], []
                if events:
                    for m in range(len(events)):
                        for tt, zz in zip(sol.t_events[m],
                                          sol.y_events[m]):
                            if float(tt) == float(tspan[0]):
                                continue  # no event at t0
                            te_list.append(float(tt))
                            ye_list.append(unpack(zz))
                            ie_list.append(m + 1)
                    order = np.argsort(
                        [direction * tt for tt in te_list])
                    te_list = [te_list[i] for i in order]
                    ye_list = [ye_list[i] for i in order]
                    ie_list = [ie_list[i] for i in order]
            if nonnegative and len(ys):
                ys = ys.copy()
                for j in nonnegative:
                    ys[:, j] = np.where(
                        np.real(ys[:, j]) < 0, 0, ys[:, j])
            if outputfcn is not None and not stop_at_start:
                # OutputFcn stop: truncate at the first
                # output point whose call returns nonzero
                # (integration already done; stated).
                for i in range(len(ts)):
                    if output_call(ts[i], ys[i], ""):
                        ts, ys = ts[:i + 1], ys[:i + 1]
                        break
                output_call(np.empty(0), np.empty(0), "done")
            yps = np.array([f(tt, yy)
                            for tt, yy in zip(ts, ys)]) \
                if len(ts) else np.empty((0, n))
            if stats_on:
                it.output.append(
                    f"{name}: {nsteps} گام موفق، 0 گام "
                    f"ناموفق، {count[0]} ارزیابی تابع")
            stats = StructArray(
                ["nsteps", "nfailed", "nfevals"], [[{
                    "nsteps": np.array([[float(nsteps)]]),
                    "nfailed": np.array([[0.0]]),
                    "nfevals": np.array([[float(count[0])]]),
                }]])
            extdata = StructArray(
                ["odefun", "options", "varargins"], [[{
                    "odefun": a[0],
                    "options": a[3] if len(a) >= 4
                    else empty_array(),
                    "varargins": CellArray([list(extra)]),
                }]])
            if it._nout_stack[-1] <= 1:
                fields = ["x", "y", "yp", "solver", "stats",
                          "extdata"]
                data = {
                    "x": ts.reshape(1, -1),
                    "y": ys.T.copy(),
                    "yp": yps.T.copy(),
                    "solver": name,
                    "stats": stats,
                    "extdata": extdata,
                }
                if events:
                    fields += ["xe", "ye", "ie"]
                    data["xe"] = np.array(
                        te_list, dtype=float).reshape(1, -1)
                    data["ye"] = np.array(ye_list).T.copy() \
                        if ye_list else np.empty((n, 0))
                    data["ie"] = np.array(
                        ie_list, dtype=float).reshape(1, -1)
                return StructArray(fields, [[data]])
            te_arr = np.array(te_list, dtype=float).reshape(-1, 1) \
                if te_list else np.empty((0, 1))
            ye_arr = np.array(ye_list) if ye_list \
                else np.empty((0, n))
            ie_arr = np.array(ie_list, dtype=float).reshape(-1, 1) \
                if ie_list else np.empty((0, 1))
            return multi_out(it, [ts.reshape(-1, 1), ys,
                                  te_arr, ye_arr, ie_arr])

        return run

    # ---------------- odeget / bvpget --------------------
    def make_get(name, valid_fields):
        def run(it, a):
            if len(a) not in (2, 3):
                err(name, "دو یا سه ورودی می‌خواهد: "
                    f"v = {name}(options, 'RelTol')")
            if not isinstance(a[1], str):
                err(name, "نام گزینه رشته است")
            canon = next((c for c in valid_fields
                          if c.lower() == a[1].strip().lower()),
                         None)
            if canon is None:
                # No field list here: it would contain
                # 'MassSingular'/'SingularTerm', and core
                # friendly_error rewrites any message
                # containing "Singular" to the singular-
                # matrix text (defect class 2's root).
                err(name, f"گزینهٔ ناشناخته {a[1]!r}")
            if is_empty(a[0]):
                return a[2] if len(a) == 3 else empty_array()
            fields = struct_fields(name, a[0])
            for f in fields:
                if f.lower() == canon.lower():
                    v = fields[f]
                    if is_empty(v):
                        break
                    return v
            return a[2] if len(a) == 3 else empty_array()

        return run

    # ---------------- odextend ---------------------------
    def odextend(it, a):
        name = "odextend"
        if len(a) not in (3, 4, 5):
            err(name, "سه تا پنج ورودی می‌خواهد: "
                "solext = odextend(sol, odefun, tfinal)")
        sol = a[0]
        if not isinstance(sol, StructArray) or sol.size != 1 \
                or not {"x", "y", "solver"} <= set(sol.fields):
            err(name, "ورودی نخست ساختار جواب حل‌گر ODE است")
        fields = sol.data[0][0]
        xs = numeric(name, fields["x"]).ravel().astype(float)
        ys = numeric(name, fields["y"])
        if len(xs) < 1 or ys.ndim != 2 \
                or ys.shape[1] != len(xs):
            err(name, "ساختار جواب x و y سازگار می‌خواهد")
        solver = fields["solver"]
        if not isinstance(solver, str):
            err(name, "sol.solver نام حل‌گر است")
        direction = np.sign(xs[-1] - xs[0]) if len(xs) > 1 \
            else 1.0
        if direction == 0:
            direction = 1.0
        tf_mat = numeric(name, a[2])
        if tf_mat.size != 1 or np.iscomplexobj(tf_mat) \
                or not np.all(np.isfinite(tf_mat)):
            err(name, "tfinal اسکالر متناهی است")
        tfinal = float(tf_mat.ravel()[0])
        if (tfinal - xs[-1]) * direction <= 0:
            err(name, "tfinal باید در جهت انتگرال‌گیری و "
                "فراتر از sol.x(end) باشد")
        extdata = fields.get("extdata")
        ext_fields = extdata.data[0][0] \
            if isinstance(extdata, StructArray) \
            and extdata.size == 1 else {}
        odefun = a[1]
        if is_empty(odefun):
            if "odefun" not in ext_fields:
                err(name, "odefun خالی به sol.extdata نیاز "
                    "دارد و این sol آن را ندارد؛ تابع را "
                    "صریح بده")
            odefun = ext_fields["odefun"]
        y0 = ys[:, -1].copy()
        if len(a) >= 4 and not is_empty(a[3]):
            y0_mat = numeric(name, a[3])
            if y0_mat.size != ys.shape[0] \
                    or min(y0_mat.shape) != 1:
                err(name, f"y0 بردار {ys.shape[0]}تایی است")
            y0 = y0_mat.ravel().copy()
        options = a[4] if len(a) == 5 else \
            ext_fields.get("options", empty_array())
        if is_empty(options):
            # MATLAB reuses the original options from
            # sol.extdata; a core sol has none (defect
            # class 3), so the original tolerances are
            # unrecoverable.  Extending at solver defaults
            # (RelTol 1e-3) would silently degrade a
            # tightly-solved sol, so extend tighter than
            # default instead (stated approximation).
            options = StructArray(
                ["RelTol", "AbsTol"], [[{
                    "RelTol": np.array([[1e-8]]),
                    "AbsTol": np.array([[1e-11]])}]])
        extra = []
        varargins = ext_fields.get("varargins")
        if isinstance(varargins, CellArray) \
                and varargins.data:
            extra = list(varargins.data[0])
        new_sol = call(it, solver,
                       [odefun,
                        np.array([[xs[-1], tfinal]]),
                        y0.reshape(-1, 1), options] + extra)
        if not isinstance(new_sol, StructArray) \
                or new_sol.size != 1:
            err(name, f"حل‌گر {solver} ساختار جواب نداد")
        nf = new_sol.data[0][0]
        nxs = numeric(name, nf["x"]).ravel().astype(float)
        nys = numeric(name, nf["y"])
        # drop the duplicated junction point
        if len(nxs) and nxs[0] == xs[-1]:
            nxs, nys = nxs[1:], nys[:, 1:]
            nyp = numeric(name, nf["yp"])[:, 1:] \
                if "yp" in nf else None
        else:
            nyp = numeric(name, nf["yp"]) if "yp" in nf \
                else None
        out_fields = ["x", "y"]
        data = {"x": np.concatenate([xs, nxs]).reshape(1, -1),
                "y": np.hstack([ys, nys])}
        if "yp" in fields and nyp is not None:
            out_fields.append("yp")
            data["yp"] = np.hstack(
                [numeric(name, fields["yp"]), nyp])
        out_fields.append("solver")
        data["solver"] = solver
        if "stats" in nf:
            out_fields.append("stats")
            data["stats"] = nf["stats"]
        if "extdata" in nf:
            out_fields.append("extdata")
            data["extdata"] = nf["extdata"]
        elif extdata is not None:
            out_fields.append("extdata")
            data["extdata"] = extdata
        for ev_f in ("xe", "ye", "ie"):
            old = numeric(name, fields[ev_f]) \
                if ev_f in fields else None
            new = numeric(name, nf[ev_f]) \
                if ev_f in nf else None
            if old is None and new is None:
                continue
            if old is None:
                merged = new
            elif new is None or new.size == 0:
                merged = old
            elif old.size == 0:
                merged = new
            else:
                merged = np.hstack([old, new])
            out_fields.append(ev_f)
            data[ev_f] = merged
        return StructArray(out_fields, [[data]])

    # ---------------- bvp5c ------------------------------
    def bvp5c(it, a):
        name = "bvp5c"
        if len(a) < 3:
            err(name, "سه ورودی می‌خواهد: sol = bvp5c(@ode, "
                "@bc, bvpinit([a b], y0))")
        extra = list(a[4:]) if len(a) >= 4 else []
        init = a[2]
        if not isinstance(init, StructArray) or init.size != 1 \
                or not {"x", "y"} <= set(init.fields):
            err(name, "solinit ساختار bvpinit است: "
                "bvpinit([a b], y0)")
        fields = init.data[0][0]
        x_mesh = numeric(name, fields["x"]).ravel().astype(float)
        y_guess = numeric(name, fields["y"])
        if len(x_mesh) < 2 or y_guess.ndim != 2 \
                or y_guess.shape[1] != len(x_mesh) \
                or not np.all(np.diff(x_mesh) > 0):
            err(name, "solinit.x مش صعودی و solinit.y ماتریس "
                "n در طول مش است")
        n = y_guess.shape[0]
        params0 = None
        if "parameters" in fields \
                and not is_empty(fields["parameters"]):
            p_mat = numeric(name, fields["parameters"])
            if min(p_mat.shape) != 1 \
                    or not np.all(np.isfinite(p_mat)):
                err(name, "parameters بردار متناهی حدس "
                    "پارامترهاست")
            params0 = p_mat.ravel().astype(float)
        opts = parse_options(
            name, a[3] if len(a) >= 4 else None, BVP_FIELDS)
        reltol = opt_scalar(name, opts, "RelTol", 1e-3)
        abstol = opt_scalar(name, opts, "AbsTol", 1e-6)
        if reltol <= 0 or abstol <= 0:
            err(name, "RelTol و AbsTol مثبت‌اند")
        nmax = opt_scalar(name, opts, "NMax", 5000)
        if nmax != int(nmax) or nmax < 10:
            err(name, "NMax عدد صحیح دست‌کم ۱۰ است")
        stats_on = opt_onoff(name, opts, "Stats")
        opt_onoff(name, opts, "Vectorized")
        singular = None
        if "SingularTerm" in opts:
            s_mat = numeric(name, opts["SingularTerm"])
            if s_mat.shape != (n, n):
                err(name, f"SingularTerm ماتریس {n}x{n} است")
            singular = s_mat.astype(float)
        count = [0]

        def p_arg(p):
            return [np.asarray(p, dtype=float).reshape(-1, 1)] \
                if params0 is not None else []

        def fun(xs, ys, p=None):
            out = np.zeros_like(ys, dtype=float)
            for j in range(ys.shape[1]):
                count[0] += 1
                vals = numeric(name, call(
                    it, a[0],
                    [np.array([[float(xs[j])]]),
                     ys[:, j].reshape(-1, 1).copy()]
                    + p_arg(p) + extra))
                if vals.size != n:
                    err(name, f"خروجی odefun باید {n} مؤلفه "
                        "باشد")
                out[:, j] = np.real(vals.ravel())
            return out

        def bc(ya, yb, p=None):
            vals = numeric(name, call(
                it, a[1],
                [ya.reshape(-1, 1).copy(),
                 yb.reshape(-1, 1).copy()]
                + p_arg(p) + extra))
            want = n + (len(params0) if params0 is not None
                        else 0)
            if vals.size != want:
                err(name, f"خروجی bcfun باید {want} مؤلفه "
                    f"باشد، {vals.size} آمد")
            return np.real(vals.ravel()).astype(float)

        fun_jac = None
        if "FJacobian" in opts:
            fj = opts["FJacobian"]

            def fun_jac(xs, ys, p=None):
                out = np.zeros((n, n, len(xs)))
                for j in range(len(xs)):
                    jm = numeric(name, call(
                        it, fj,
                        [np.array([[float(xs[j])]]),
                         ys[:, j].reshape(-1, 1).copy()]
                        + p_arg(p) + extra))
                    if jm.shape != (n, n):
                        err(name, f"FJacobian ماتریس {n}x{n} "
                            "است")
                    out[:, :, j] = np.real(jm)
                return out

        bc_jac = None
        if "BCJacobian" in opts:
            bj = opts["BCJacobian"]

            def bc_jac(ya, yb, p=None):
                if isinstance(bj, CellArray):
                    cells = bj.data[0]
                    if len(cells) < 2:
                        err(name, "BCJacobian سلولی "
                            "{dBCdya, dBCdyb} است")
                    return (np.real(numeric(name, cells[0])),
                            np.real(numeric(name, cells[1])))
                outs = call(it, bj,
                            [ya.reshape(-1, 1).copy(),
                             yb.reshape(-1, 1).copy()]
                            + p_arg(p) + extra, requested=2)
                if not hasattr(outs, "__len__") \
                        or len(outs) < 2:
                    err(name, "BCJacobian دو خروجی "
                        "[dBCdya, dBCdyb] می‌دهد")
                return (np.real(numeric(name, outs[0])),
                        np.real(numeric(name, outs[1])))

        from scipy.integrate import solve_bvp
        sol = solve_bvp(
            fun, bc, x_mesh, y_guess.astype(float),
            p=params0, tol=max(min(reltol, abstol), 1e-12),
            max_nodes=int(nmax), S=singular,
            fun_jac=fun_jac, bc_jac=bc_jac)
        if not sol.success:
            err(name, f"حل ناکام ماند: {sol.message}")
        # densify on the collocation polynomial so deval's
        # Hermite read stays within tolerance (stated in
        # the module docstring for the ODE solvers)
        dense_x = []
        for i in range(len(sol.x) - 1):
            dense_x.extend(sol.x[i] + (sol.x[i + 1]
                           - sol.x[i]) * np.arange(8) / 8)
        dense_x.append(sol.x[-1])
        dense_x = np.array(dense_x)
        dense_y = sol.sol(dense_x)
        yp = fun(dense_x, dense_y, sol.p)
        if stats_on:
            it.output.append(
                f"bvp5c: {len(sol.x)} نقطهٔ مش، "
                f"{count[0]} ارزیابی تابع")
        stats = StructArray(
            ["nsteps", "nfailed", "nfevals"], [[{
                "nsteps": np.array([[float(len(sol.x))]]),
                "nfailed": np.array([[0.0]]),
                "nfevals": np.array([[float(count[0])]]),
            }]])
        parameters = np.asarray(sol.p, dtype=float) \
            .reshape(-1, 1) if sol.p is not None \
            else empty_array()
        return StructArray(
            ["x", "y", "yp", "parameters", "solver",
             "stats"], [[{
                 "x": dense_x.reshape(1, -1),
                 "y": dense_y.copy(),
                 "yp": yp,
                 "parameters": parameters,
                 "solver": "bvp5c",
                 "stats": stats}]])

    # ---------------- bvpxtend ---------------------------
    def bvpxtend(it, a):
        name = "bvpxtend"
        if len(a) not in (2, 3, 4):
            err(name, "دو تا چهار ورودی می‌خواهد: "
                "solinit = bvpxtend(sol, xnew, ynew)")
        sol = a[0]
        if not isinstance(sol, StructArray) or sol.size != 1 \
                or not {"x", "y"} <= set(sol.fields):
            err(name, "ورودی نخست ساختار جواب bvp4c/bvp5c است")
        fields = sol.data[0][0]
        xs = numeric(name, fields["x"]).ravel().astype(float)
        ys = numeric(name, fields["y"]).astype(float)
        if len(xs) < 2 or ys.ndim != 2 \
                or ys.shape[1] != len(xs):
            err(name, "ساختار جواب x و y سازگار می‌خواهد")
        n = ys.shape[0]
        params = fields.get("parameters")
        if len(a) == 4:
            params = a[3]
        xnew_arg = a[1]
        if is_empty(xnew_arg):
            # parameter-only change: same mesh and guess
            data = {"x": xs.reshape(1, -1), "y": ys.copy()}
            out_fields = ["x", "y"]
            if params is not None and not is_empty(params):
                out_fields.append("parameters")
                data["parameters"] = numeric(
                    name, params).reshape(-1, 1)
            return StructArray(out_fields, [[data]])
        xnew_mat = numeric(name, xnew_arg)
        if xnew_mat.size != 1 or np.iscomplexobj(xnew_mat) \
                or not np.all(np.isfinite(xnew_mat)):
            err(name, "xnew اسکالر متناهی بیرون بازه است")
        xnew = float(xnew_mat.ravel()[0])
        if xs[0] <= xnew <= xs[-1]:
            err(name, "xnew باید بیرون بازهٔ [a, b] باشد")
        at_right = xnew > xs[-1]
        edge = -1 if at_right else 0
        extrap = "constant"
        ynew = None
        if len(a) >= 3 and not is_empty(a[2]):
            if isinstance(a[2], str):
                extrap = a[2].strip().lower()
                if extrap not in ("constant", "linear",
                                  "solution"):
                    err(name, "extrap یکی از 'constant'، "
                        "'linear' یا 'solution' است")
            else:
                y_mat = numeric(name, a[2])
                if y_mat.size != n or min(y_mat.shape) != 1:
                    err(name, f"ynew بردار {n}تایی حدس است")
                ynew = y_mat.ravel().astype(float)
        if ynew is None:
            if extrap == "constant":
                ynew = ys[:, edge].copy()
            elif extrap == "linear" or "yp" not in fields:
                if "yp" in fields:
                    slope = numeric(
                        name, fields["yp"])[:, edge]
                else:
                    j = -2 if at_right else 1
                    slope = (ys[:, edge] - ys[:, j]) \
                        / (xs[edge] - xs[j])
                ynew = ys[:, edge] \
                    + slope * (xnew - xs[edge])
            else:  # 'solution': cubic Hermite extrapolation
                j = -2 if at_right else 1
                h = xs[edge] - xs[j]
                s = (xnew - xs[j]) / h
                yp = numeric(name, fields["yp"])
                ynew = ((2 * s ** 3 - 3 * s ** 2 + 1)
                        * ys[:, j]
                        + (s ** 3 - 2 * s ** 2 + s) * h
                        * yp[:, j]
                        + (-2 * s ** 3 + 3 * s ** 2)
                        * ys[:, edge]
                        + (s ** 3 - s ** 2) * h * yp[:, edge])
        # Thin a densified mesh (bvp5c above subdivides
        # 8x for deval): a guess mesh of hundreds of
        # points makes solve_bvp exceed its node cap on
        # the extended interval (measured: bvpxtend to
        # 1.5/2/3 all failed).  MATLAB sol.x is the raw
        # solver mesh; ~50 guess points match that scale.
        if len(xs) > 60:
            keep = np.unique(np.round(
                np.linspace(0, len(xs) - 1, 50)).astype(int))
            xs, ys = xs[keep], ys[:, keep]
        if at_right:
            new_x = np.concatenate([xs, [xnew]])
            new_y = np.hstack([ys, ynew.reshape(-1, 1)])
        else:
            new_x = np.concatenate([[xnew], xs])
            new_y = np.hstack([ynew.reshape(-1, 1), ys])
        data = {"x": new_x.reshape(1, -1), "y": new_y}
        out_fields = ["x", "y"]
        if params is not None and not is_empty(params):
            out_fields.append("parameters")
            data["parameters"] = numeric(
                name, params).reshape(-1, 1)
        return StructArray(out_fields, [[data]])

    def solver_entry(name, method, desc):
        return (make_solver(name, method),
                f"[t, y] = {name}(@(t, y) -y, [0 1], 1)  یا  "
                f"sol = {name}(@f, tspan, y0, options)  یا  "
                f"[t, y, te, ye, ie] = {name}(@f, tspan, y0, "
                "options)\n" + desc + "\n"
                f"مثال: [t, y] = {name}(@(t, y) -y, [0 1], 1)",
                (-1, 5), CAT)

    return {
        "ode113": solver_entry(
            "ode113", "DOP853",
            "حل‌گر غیرسخت مرتبهٔ متغیر (در تراز Dormand-Prince "
            "مرتبهٔ ۸)؛ برای تلرانس تنگ و تابع "
            "گران از ode45 بهتر است. tspan و y0 و options "
            "(odeset) و خروجی sol یا [t, y, te, ye, ie] همان "
            "قاعدهٔ ode45 را دارند."),
        "ode78": solver_entry(
            "ode78", "DOP853",
            "حل‌گر غیرسخت مرتبهٔ بالا (در تراز Dormand-Prince "
            "مرتبهٔ ۸)؛ برای تلرانس تنگ از ode45 بهتر است. "
            "رابطش همان ode45 است."),
        "ode89": solver_entry(
            "ode89", "DOP853",
            "حل‌گر غیرسخت مرتبهٔ بالا (در تراز Dormand-Prince "
            "مرتبهٔ ۸)؛ برای تلرانس بسیار تنگ. رابطش همان "
            "ode45 است."),
        "odeget": (
            make_get("odeget", ODE_FIELDS),
            "v = odeget(options, 'RelTol')  یا  "
            "v = odeget(options, 'AbsTol', 1e-9)\n"
            "مقدار گزینه را از ساختار odeset می‌خواند؛ "
            "تنظیم‌نشده [] یا مقدار پیش‌فرض داده‌شده است و "
            "نام به بزرگی حروف حساس نیست.\n"
            "مثال: v = odeget(odeset('RelTol', 1e-6), "
            "'RelTol')",
            (-1, 1), CAT),
        "odextend": (
            odextend,
            "solext = odextend(sol, odefun, tfinal)  یا  "
            "odextend(sol, [], tfinal)  یا  "
            "odextend(sol, odefun, tfinal, y0, options)\n"
            "جواب sol را با همان حل‌گر تا tfinal ادامه "
            "می‌دهد؛ odefun خالی تابع نخستین را از "
            "sol.extdata برمی‌دارد.\n"
            "مثال: sol2 = odextend(ode45(@(t, y) -y, "
            "[0 1], 1), @(t, y) -y, 2)",
            (-1, 1), CAT),
        "bvp5c": (
            bvp5c,
            "sol = bvp5c(@ode, @bc, bvpinit([a b], y0))  یا  "
            "sol = bvp5c(@ode, @bc, solinit, options)\n"
            "مسئلهٔ مقدار مرزی دو نقطه‌ای مرتبهٔ پنجم؛ "
            "solinit.parameters پارامتر ناشناخته می‌آورد و "
            "پاسخ در sol.parameters است. گزینه‌ها با bvpset "
            "است (FJacobian و BCJacobian هم).\n"
            "مثال: sol = bvp5c(@(x, y) [y(2); -y(1)], "
            "@(ya, yb) [ya(1); yb(1) - sin(1)], "
            "bvpinit(linspace(0, 1, 5), [0; 1]))",
            (-1, 1), CAT),
        "bvpget": (
            make_get("bvpget", BVP_FIELDS),
            "v = bvpget(options, 'RelTol')  یا  "
            "v = bvpget(options, 'AbsTol', 1e-9)\n"
            "مقدار گزینه را از ساختار bvpset می‌خواند؛ "
            "تنظیم‌نشده [] یا مقدار پیش‌فرض داده‌شده است.\n"
            "مثال: v = bvpget(bvpset('RelTol', 1e-6), "
            "'RelTol')",
            (-1, 1), CAT),
        "bvpxtend": (
            bvpxtend,
            "solinit = bvpxtend(sol, xnew)  یا  "
            "bvpxtend(sol, xnew, ynew)  یا  "
            "bvpxtend(sol, xnew, 'linear')\n"
            "از جواب sol روی [a, b] حدس آغازین برای بازهٔ "
            "گسترش‌یافته تا xnew می‌سازد.\n"
            "مثال: si = bvpxtend(bvp4c(@(x, y) "
            "[y(2); -y(1)], @(ya, yb) [ya(1); "
            "yb(1) - sin(1)], bvpinit(linspace(0, 1, 5), "
            "[0; 1])), 2, [sin(2); cos(2)])",
            (-1, 1), CAT),
    }
