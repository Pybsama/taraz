"""Plan-2 step 246 (Lane 2): control-system family
differential fuzz.  Inventory: tf/ss/zpk/pid, pole/zero/
dcgain/order/isstable, series/parallel/feedback, bode/
nyquist/nichols/sigma/freqresp/evalfr, margin, step/
impulse/lsim/initial, stepinfo/lsiminfo, c2d/d2c/d2d,
minreal, damp, sysbandwidth, getPeakGain, hsvd, balred,
lqr/place/acker/ctrb/obsv, gensig/chirp/square/sawtooth
exist; pidstd, piddata, pidstddata, hasdelay, totaldelay,
hankelsv, get, set, ss2ss and dss were undefined (every
call died with "undefined function") and are registered
here.  An ext module cannot override a core name (the
loader raises on a collision; only ext_compat* may), so
every defect in the existing names is catalogued below
for the coordinator.

Registered here, per the documented MathWorks contract:
- pidstd(Kp[,Ti[,Td[,N]]]): standard-form PID
  C = Kp(1 + 1/(Ti s) + Td s/((Td/N)s+1)), defaults
  Ti=Inf, Td=0, N=10; struct carries Kp/Ti/Td/N/Ts plus
  Numerator/Denominator like pid.  Discrete pidstd
  (Ts>0) errors, stated -- same limitation as core pid.
- piddata(C) -> [Kp,Ki,Kd,Tf,Ts] and pidstddata(C) ->
  [Kp,Ti,Td,N,Ts], each accepting pid or pidstd structs
  and converting (Ki=Kp/Ti, Kd=Kp*Td, Tf=Td/N and back;
  Ki=0 gives Ti=Inf, Tf=0 with Td>0 gives N=Inf).
- hasdelay(sys) / totaldelay(sys): sums InputDelay/
  OutputDelay/ioDelay fields (absent = 0); discrete
  sample delays are converted to seconds via Ts.
- hankelsv(sys): Hankel singular values
  sqrt(eig(Wc*Wo)), descending, continuous and discrete
  gramians; unstable systems error.
- get(sys[, 'Prop']) / set(sys,'Prop',value,...):
  property read/write on system structs; get(sys)
  returns the property struct, set(sys) the name list.
- ss2ss(sys,T): similarity transform A'=T A T^-1,
  B'=T B, C'=C T^-1 (E likewise), transfer unchanged.
- dss(A,B,C,D,E[,Ts]): descriptor model; invertible E
  is folded to A2=E\\A, B2=E\\B for Numerator/
  Denominator (Faddeev-LeVerrier) and E stays in the
  struct.  Singular E (algebraic constraints) errors,
  stated.

Witness: fuzz_246.py, seeded differential fuzz against
SciPy (cont2discrete, solve_continuous_are, expm,
lyapunov, place_poles) and independent analytic
encodings of the documented contract (margin crossover
search, stepinfo/lsiminfo definitions with interpolated
crossings, matched pole-zero, prewarp bilinear, discrete
damp via s=log(p)/Ts, pid/pidstd formulas, gensig/
chirp/square/sawtooth): 9,102 cases on seeds
246246/2718/42.  Mismatches BEFORE this module: 3,300.
AFTER: 2,925, every remaining mismatch a defect below
(piddata-pidstd 288, hankelsv 69, get/set/ss2ss/dss 12
and hasdelay/totaldelay 6 fixed here).  Exact (0
mismatches): tf/ss/zpk/pid construction, pole/zero,
dcgain/order/isstable/isdt, series/parallel/feedback,
continuous bode/nyquist/nichols/sigma, freqresp/evalfr
(continuous and discrete), continuous step/impulse/
lsim (FOH), c2d zoh/foh/impulse/tustin, d2c tustin,
d2d, minreal, continuous damp, tfdata/zpkdata/ssdata
roundtrips, hsvd values, lqr/place/acker/ctrb/obsv
matrix forms, chirp/square/sawtooth, and the 23-case
error contract.  Excluded as unverified: margin Pm
branch for negative DC gain (360-degree ambiguity),
bode/nyquist/freqresp output shape (MATLAB 3-D vs
Taraz column), stepinfo(sys) horizon choice, discrete
pid/pidstd formulas, connect with named I/O.

Defect classes in existing code (counts over the three
seeds, minimal repro, expected, actual) -- all in mr.py
or earlier ext modules, recorded for the coordinator:

1. Discrete systems simulated/evaluated as continuous
   (Ts ignored): bode-disc 73/90, nyquist-disc 73/90,
   margin-disc 90/90, step/impulse-disc 163/180,
   lsim-disc 73/90, damp-disc 73/73, sysbandwidth
   discrete share of 71/228.  Repros:
   [y,t]=step(tf([0.0952],[1 -0.9048],0.1),[0 0.1 0.2])
   gives y=[0 0.00996 0.02087], expected
   [0 0.0952 0.1813] (z-polynomial delay); bode of
   tf([1],[1 -0.5],0.1) at w=[0 1] gives mag
   [2 0.894] phase [-180 -116.6], expected mag
   [2 1.980] phase [0 -5.7]; damp of the same gives
   wn=0.5 zeta=-1, expected wn=6.931 zeta=1;
   sysbandwidth(tf([0.5],[1 -0.5],0.1)) gives 0.5,
   expected 7.226; stepinfo of a discrete system
   reports Peak=894 (continuous sim of pole 0.9048).
   freqresp/evalfr/dcgain/isstable handle Ts correctly,
   so the fix is per-function.  Discrete impulse of a
   biproper system also errors instead of y(0)=D/Ts.
2. margin no-crossover frequencies and data form
   (margin-cont 127/138, margin-data-form 3/3):
   [Gm,Pm,Wcg,Wcp]=margin(tf(1,[1 1])) gives
   [Inf Inf Inf Inf], documented [Inf Inf NaN NaN]
   (no crossover frequency exists).  margin(mag,phase,w)
   is rejected ("margin(sys) only").
3. System arithmetic operators absent (690/690):
   tf(1,[1 1])*tf(2,[1 2]), sys+sys, -sys, 2.5*sys,
   inv(sys) and sys^-1 all die in the struct operator
   dispatch.  series/parallel/feedback equivalents are
   exact, so the algebra exists; the operators do not.
4. stepinfo/lsiminfo settling definition and forms
   (stepinfo-data 120/120, stepinfo-forms 240/240,
   lsiminfo 120/120): SettlingTime is the last sample
   outside the band (stepinfo) resp. a later sample
   (lsiminfo), not the interpolated band crossing:
   stepinfo([0 0.5 0.9 1],[0 1 2 3]).SettlingTime=2,
   lsiminfo same data =3, documented 2.8 for both.
   stepinfo(y,t,yfinal), stepinfo(y,t,yfinal,yinit)
   and the 'SettlingTimeThreshold'/'RiseTimeLimits'
   name-value options are rejected (parsed as t).
   Fields SettlingMin/SettlingMax/TransientTime absent.
5. c2d 'prewarp' and 'matched' missing (276/276):
   c2d(tf(1,[1 1]),0.1,'matched') and
   c2d(...,0.1,'prewarp',1) error listing only
   zoh/foh/impulse/tustin.  d2c 'matched' likewise
   (probed).
6. Constructor documented forms (24/36 remaining):
   tf('s') and tf('z',0.1) rejected; improper
   tf([1 0],1) rejected ("not proper") though MATLAB
   allows it; tf(1,[1 1],-1) (unspecified Ts) rejected;
   tf(1,[1 1],'InputDelay',2) name-value rejected, so
   no delay can ever be set; complex coefficients
   tf([1+1i],[1 1]) rejected.
7. Missing system overloads of matrix functions
   (norm-sys 207/207, bandwidth-overload 138/138,
   gram-sys 138/138): norm(sys,inf) (Hinf),
   norm(sys,2) (H2), bandwidth(sys) (the -3 dB
   bandwidth sysbandwidth already computes) and
   gram(sys,'c'/'o') all die treating the struct as a
   matrix.  hsvd second output [g,gd] also rejected
   (probed).
8. step/impulse forms and options objects (12/12 +
   options-objects 3/3): step(sys,Tfinal) rejected
   (scalar parsed as time vector); third output of
   step(ss,...) returns the stepinfo struct instead of
   the state trajectory; stepDataOptions,
   lsimDataOptions, c2dOptions, d2cOptions undefined,
   so step(sys,t,opts) / c2d(sys,Ts,opts) cannot work.
9. Design functions accept matrices only
   (design-sys-forms 72/72): lqr(ss(-1,1,1,0),1,1)
   errors "four or five inputs"; estim(sys,L) and
   kalman(sys,Q,R) system forms likewise (probed),
   though the matrix forms are exact.
10. gensig square/pulse (92/288): square starts at
    +1 and takes -1 at the half period --
    gensig('square',2,4,0.5) gives [1 1 -1 -1 1...],
    documented sign(sin) form [0 1 0 -1 0...] (all
    gensig signals start at 0).  Pulse fires only when
    a sample lands exactly on a period multiple:
    gensig('pulse',1.7,4,0.25) gives a single pulse at
    t=0, expected pulses at the first sample of each
    period (mod(t,tau)<Ts).
11. getPeakGain peak at infinity (44/138): biproper
    systems whose peak is the high-frequency gain
    report a huge finite fpeak instead of Inf:
    getPeakGain(tf([5 1],[1 1])) gives [5 4.22e7],
    expected [5 Inf].
12. connect undefined (3/3): block-diagram connection
    by named inputs/outputs has no implementation;
    append/frd exist but systems carry no InputName/
    OutputName fields, so connect cannot be built in
    an ext module alone.
13. Discrete pid rejected (probed, not fuzz-counted):
    pid(1,2,3,0.5,0.1) errors; documented discrete
    pid/pidstd formulas are unimplemented in core and
    here (stated in pidstd help).
"""


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    StructArray = H["StructArray"]
    CellArray = H["CellArray"]
    multi_out = H["multi_out"]
    solve_lyap = H["lazy_attr"](
        "scipy.linalg", "solve_continuous_lyapunov")
    solve_dlyap = H["lazy_attr"](
        "scipy.linalg", "solve_discrete_lyapunov")
    CAT = "سامانهٔ خطی و کنترل"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def scalar(name, v):
        arr = H["as_array"](v)
        if isinstance(arr, str) or arr.size != 1 \
                or np.iscomplexobj(arr):
            err(name, "اسکالر حقیقی می‌خواهد")
        return float(arr.ravel()[0])

    def matrix(name, v):
        arr = H["as_array"](v)
        if isinstance(arr, str) or arr.ndim != 2 \
                or np.iscomplexobj(arr) \
                or not np.all(np.isfinite(arr)):
            err(name, "ماتریس حقیقی و متناهی می‌خواهد")
        return arr.astype(float)

    def sys_fields(name, v):
        if not isinstance(v, StructArray) or v.size != 1 \
                or "Numerator" not in v.fields \
                or "Denominator" not in v.fields:
            err(name, "سامانهٔ خطی می‌خواهد: tf یا ss یا zpk یا pid")
        return v.data[0][0]

    def make_struct(fields):
        names = list(fields)
        return StructArray(names, [[{
            k: (np.array([[fields[k]]], dtype=float)
                if np.isscalar(fields[k])
                else np.asarray(fields[k], dtype=float))
            for k in names}]])

    def tf_of_ss(A, B, C, D):
        """Numerator/denominator of a SISO ss via Faddeev-LeVerrier."""
        n = A.shape[0]
        if n == 0:
            return np.array([[D[0, 0]]]), np.array([[1.0]])
        # den = det(sI-A) coefficients; adjugate polys R_k
        den = [1.0]
        R = np.eye(n)
        adj = [R.copy()]
        for k in range(1, n + 1):
            c = -np.trace(A @ R) / k
            den.append(c)
            R = A @ R + c * np.eye(n)
            if k < n:
                adj.append(R.copy())
        num = np.zeros(n + 1)
        num[0] = D[0, 0]
        for k in range(n):
            num[k + 1] = float((C @ adj[k] @ B)[0, 0]) \
                + D[0, 0] * den[k + 1]
        nz = np.nonzero(num)[0]
        num = num[nz[0]:] if len(nz) else np.array([0.0])
        return num.reshape(1, -1), np.array(den).reshape(1, -1)

    def ss_fields(name, d):
        if all(k in d for k in ("A", "B", "C", "D")):
            return (matrix(name, d["A"]), matrix(name, d["B"]),
                    matrix(name, d["C"]), matrix(name, d["D"]))
        # tf/zpk/pid struct: controllable canonical form
        num = matrix(name, d["Numerator"]).ravel()
        den = matrix(name, d["Denominator"]).ravel()
        nz = np.nonzero(num)[0]
        num = num[nz[0]:] if len(nz) else np.array([0.0])
        n = len(den) - 1
        if n == 0:
            return (np.zeros((0, 0)), np.zeros((0, 1)),
                    np.zeros((1, 0)),
                    np.array([[num[-1] / den[0]]]))
        a = den / den[0]
        b = np.zeros(n + 1)
        b[n + 1 - len(num):] = num / den[0]
        A = np.zeros((n, n))
        A[0, :] = -a[1:]
        if n > 1:
            A[1:, :-1] = np.eye(n - 1)
        B = np.zeros((n, 1))
        B[0, 0] = 1.0
        C = (b[1:] - b[0] * a[1:]).reshape(1, -1)
        return A, B, C, np.array([[b[0]]])

    def ts_of(d):
        return float(np.asarray(d["Ts"]).ravel()[0]) \
            if "Ts" in d else 0.0

    # ---------------- pidstd / piddata / pidstddata ----------------
    def pidstd(it, a):
        if not 1 <= len(a) <= 5:
            err("pidstd", "pidstd(Kp) یا pidstd(Kp,Ti,Td,N) "
                "یا pidstd(Kp,Ti,Td,N,Ts) می‌خواهد")
        kp = scalar("pidstd", a[0])
        ti = scalar("pidstd", a[1]) if len(a) > 1 else np.inf
        td = scalar("pidstd", a[2]) if len(a) > 2 else 0.0
        nn = scalar("pidstd", a[3]) if len(a) > 3 else 10.0
        ts = scalar("pidstd", a[4]) if len(a) > 4 else 0.0
        if ts != 0:
            err("pidstd", "pidstd گسسته (Ts > 0) در تراز نیست؛ "
                "pidstd پیوسته با Ts برابر 0 بساز")
        if ti == 0 or nn == 0:
            err("pidstd", "Ti و N ناصفرند")
        # C = Kp(1 + 1/(Ti s) + Td s/((Td/N)s + 1))
        ki = kp / ti if np.isfinite(ti) else 0.0
        if td != 0:
            tf_ = td / nn
            num = [kp * td + kp * tf_, kp + ki * tf_, ki]
            den = [tf_, 1.0, 0.0]
            if ki == 0:
                num, den = num[:2], den[:2]
        elif ki != 0:
            num, den = [kp, ki], [1.0, 0.0]
        else:
            num, den = [kp], [1.0]
        return make_struct({
            "Kp": kp, "Ti": ti, "Td": td, "N": nn, "Ts": 0.0,
            "Numerator": np.array([num], dtype=float),
            "Denominator": np.array([den], dtype=float)})

    def pid_params(name, d):
        """(Kp, Ki, Kd, Tf, Ts) from a pid or pidstd struct."""
        if "Kp" in d and "Ki" in d:
            return tuple(float(np.asarray(d[k]).ravel()[0])
                         for k in ("Kp", "Ki", "Kd", "Tf", "Ts"))
        if "Kp" in d and "Ti" in d:
            kp, ti, td, nn, ts = (
                float(np.asarray(d[k]).ravel()[0])
                for k in ("Kp", "Ti", "Td", "N", "Ts"))
            ki = kp / ti if np.isfinite(ti) and ti != 0 else 0.0
            return kp, ki, kp * td, td / nn if nn else 0.0, ts
        err(name, "کنترل‌کنندهٔ pid یا pidstd می‌خواهد")

    def piddata(it, a):
        if len(a) != 1:
            err("piddata", "[Kp,Ki,Kd,Tf,Ts] = piddata(C) می‌خواهد")
        d = sys_fields("piddata", a[0])
        return multi_out(it, [np.array([[v]])
                              for v in pid_params("piddata", d)])

    def pidstddata(it, a):
        if len(a) != 1:
            err("pidstddata",
                "[Kp,Ti,Td,N,Ts] = pidstddata(C) می‌خواهد")
        d = sys_fields("pidstddata", a[0])
        if "Ti" in d:
            vals = [float(np.asarray(d[k]).ravel()[0])
                    for k in ("Kp", "Ti", "Td", "N", "Ts")]
        else:
            kp, ki, kd, tf_, ts = pid_params("pidstddata", d)
            ti = kp / ki if ki != 0 else np.inf
            td = kd / kp if kp != 0 else 0.0
            nn = td / tf_ if tf_ != 0 else (np.inf if td != 0
                                            else 10.0)
            vals = [kp, ti, td, nn, ts]
        return multi_out(it, [np.array([[v]]) for v in vals])

    # ---------------- hasdelay / totaldelay ----------------
    def delay_total(d):
        total = 0.0
        for k in ("InputDelay", "OutputDelay", "ioDelay"):
            if k in d:
                total += float(np.sum(np.asarray(
                    d[k], dtype=float)))
        ts = ts_of(d)
        return total * ts if ts > 0 else total

    def hasdelay(it, a):
        if len(a) != 1:
            err("hasdelay", "hasdelay(sys) می‌خواهد")
        d = sys_fields("hasdelay", a[0])
        return H["logical_scalar"](delay_total(d) != 0)

    def totaldelay(it, a):
        if len(a) != 1:
            err("totaldelay", "totaldelay(sys) می‌خواهد")
        d = sys_fields("totaldelay", a[0])
        return np.array([[delay_total(d)]])

    # ---------------- hankelsv ----------------
    def hankelsv(it, a):
        if len(a) != 1:
            err("hankelsv", "hankelsv(sys) می‌خواهد")
        d = sys_fields("hankelsv", a[0])
        A, B, C, D = ss_fields("hankelsv", d)
        if A.shape[0] == 0:
            return np.zeros((0, 1))
        ts = ts_of(d)
        poles = np.linalg.eigvals(A)
        if ts > 0:
            if np.any(np.abs(poles) >= 1):
                err("hankelsv", "سامانهٔ پایدار می‌خواهد")
            Wc = solve_dlyap(A, B @ B.T)
            Wo = solve_dlyap(A.T, C.T @ C)
        else:
            if np.any(poles.real >= 0):
                err("hankelsv", "سامانهٔ پایدار می‌خواهد")
            Wc = solve_lyap(A, -B @ B.T)
            Wo = solve_lyap(A.T, -C.T @ C)
        ev = np.linalg.eigvals(Wc @ Wo).real
        hsv = np.sqrt(np.maximum(np.sort(ev)[::-1], 0.0))
        return hsv.reshape(-1, 1)

    # ---------------- get / set ----------------
    def get(it, a):
        if not 1 <= len(a) <= 2:
            err("get", "get(sys) یا get(sys,'Ts') می‌خواهد")
        d = sys_fields("get", a[0])
        if len(a) == 1:
            return make_struct({k: np.asarray(d[k])
                                for k in a[0].fields})
        prop = a[1]
        if not isinstance(prop, str):
            err("get", "نام ویژگی رشته است: get(sys,'Ts')")
        for k in a[0].fields:
            if k.lower() == prop.lower():
                return d[k]
        err("get", f"ویژگی {prop!r} در سامانه نیست؛ ویژگی‌ها: "
            + ", ".join(a[0].fields))

    def set_(it, a):
        if len(a) == 1:
            sys_fields("set", a[0])
            return CellArray(np.array(
                [[k] for k in a[0].fields], dtype=object))
        if len(a) % 2 == 0:
            err("set", "set(sys,'Ts',0.1) جفت نام-مقدار می‌خواهد")
        d = dict(sys_fields("set", a[0]))
        fields = list(a[0].fields)
        for i in range(1, len(a), 2):
            prop = a[i]
            if not isinstance(prop, str):
                err("set", "نام ویژگی رشته است")
            key = next((k for k in fields
                        if k.lower() == prop.lower()), prop)
            if key not in fields:
                fields.append(key)
            v = a[i + 1]
            d[key] = v if isinstance(v, (StructArray, CellArray)) \
                else np.asarray(H["as_array"](v), dtype=float) \
                if not isinstance(H["as_array"](v), str) else v
        return StructArray(fields, [[{k: d[k] for k in fields}]])

    # ---------------- ss2ss / dss ----------------
    def ss2ss(it, a):
        if len(a) != 2:
            err("ss2ss", "sys = ss2ss(sys,T) می‌خواهد")
        d = sys_fields("ss2ss", a[0])
        A, B, C, D = ss_fields("ss2ss", d)
        T = matrix("ss2ss", a[1])
        if T.shape != A.shape:
            err("ss2ss", "T هم‌اندازهٔ A است")
        try:
            Ti = np.linalg.inv(T)
        except np.linalg.LinAlgError:
            err("ss2ss", "T وارون‌پذیر نیست")
        fields = {"A": T @ A @ Ti, "B": T @ B, "C": C @ Ti,
                  "D": D, "Ts": ts_of(d),
                  "Numerator": np.asarray(d["Numerator"],
                                          dtype=float),
                  "Denominator": np.asarray(d["Denominator"],
                                            dtype=float)}
        if "E" in d:
            fields["E"] = T @ matrix("ss2ss", d["E"]) @ Ti
        return make_struct(fields)

    def dss(it, a):
        if len(a) not in (5, 6):
            err("dss", "dss(A,B,C,D,E) یا dss(A,B,C,D,E,Ts) "
                "می‌خواهد")
        A, B, C, D, E = (matrix("dss", v) for v in a[:5])
        ts = scalar("dss", a[5]) if len(a) == 6 else 0.0
        if ts < 0:
            err("dss", "Ts نامنفی است")
        if A.shape[0] != A.shape[1] or E.shape != A.shape \
                or B.shape[0] != A.shape[0] \
                or C.shape[1] != A.shape[1]:
            err("dss", "ابعاد A و B و C و E نمی‌خواند")
        try:
            A2 = np.linalg.solve(E, A)
            B2 = np.linalg.solve(E, B)
        except np.linalg.LinAlgError:
            err("dss", "E تکین است؛ مدل توصیفی با قید جبری در "
                "تراز نیست")
        num, den = tf_of_ss(A2, B2, C, D)
        return make_struct({
            "A": A, "B": B, "C": C, "D": D, "E": E, "Ts": ts,
            "Numerator": num, "Denominator": den})

    return {
        "pidstd": (pidstd,
                   "C = pidstd(Kp,Ti,Td,N) یا pidstd(Kp,Ti) "
                   "یا pidstd(Kp)\n"
                   "کنترل‌کنندهٔ PID به فرم استاندارد: "
                   "C = Kp(1 + 1/(Ti s) + Td s/((Td/N)s+1))؛ "
                   "پیش‌فرض Ti=Inf و Td=0 و N=10 است. "
                   "فرم گسسته در تراز نیست.\n"
                   "مثال: C = pidstd(2,4,0.5,10)",
                   (-1, 1), CAT),
        "piddata": (piddata,
                    "[Kp,Ki,Kd,Tf,Ts] = piddata(C)\n"
                    "بهره‌های فرم موازی pid یا pidstd را "
                    "برمی‌گرداند.\n"
                    "مثال: [Kp,Ki,Kd,Tf] = piddata(pid(1,2,3,0.5))",
                    (1, 5), CAT),
        "pidstddata": (pidstddata,
                       "[Kp,Ti,Td,N,Ts] = pidstddata(C)\n"
                       "پارامترهای فرم استاندارد pidstd یا pid را "
                       "برمی‌گرداند.\n"
                       "مثال: [Kp,Ti,Td,N] = "
                       "pidstddata(pidstd(2,4,0.5,10))",
                       (1, 5), CAT),
        "hasdelay": (hasdelay,
                     "b = hasdelay(sys)\n"
                     "اگر سامانه تأخیر ورودی/خروجی داشته باشد "
                     "true است.\n"
                     "مثال: b = hasdelay(tf(1,[1 1]))",
                     (1, 1), CAT),
        "totaldelay": (totaldelay,
                       "td = totaldelay(sys)\n"
                       "مجموع تأخیرهای ورودی و خروجی سامانه؛ "
                       "در مدل گسسته تأخیر نمونه‌ای به ثانیه "
                       "برمی‌گردد.\n"
                       "مثال: td = totaldelay(tf(1,[1 1]))",
                       (1, 1), CAT),
        "hankelsv": (hankelsv,
                     "hsv = hankelsv(sys)\n"
                     "مقادیر تکین هنکل سامانهٔ پایدار، نزولی: "
                     "sqrt(eig(Wc*Wo)) با گرامیان‌های کنترل‌پذیری "
                     "و مشاهده‌پذیری.\n"
                     "مثال: hsv = hankelsv(ss(-1,1,1,0))",
                     (1, 1), CAT),
        "get": (get,
                "v = get(sys,'Ts') یا s = get(sys)\n"
                "ویژگی سامانهٔ خطی را می‌خواند؛ بی نام ویژگی، "
                "ساختار همهٔ ویژگی‌ها برمی‌گردد.\n"
                "مثال: ts = get(tf(1,[1 1],0.1),'Ts')",
                (-1, 1), CAT),
        "set": (set_,
                "sys = set(sys,'Ts',0.1)\n"
                "ویژگی سامانهٔ خطی را می‌نویسد و سامانهٔ تازه "
                "برمی‌گرداند؛ set(sys) نام ویژگی‌ها را می‌دهد.\n"
                "مثال: sys = set(tf(1,[1 1]),'Ts',0.1)",
                (-1, 1), CAT),
        "ss2ss": (ss2ss,
                  "sys = ss2ss(sys,T)\n"
                  "تبدیل تشابهی فضای حالت: A و B و C با T و "
                  "وارونش دگرگون می‌شوند و تابع تبدیل همان "
                  "می‌ماند.\n"
                  "مثال: sys = ss2ss(ss(-1,1,1,0),2)",
                  (2, 1), CAT),
        "dss": (dss,
                "sys = dss(A,B,C,D,E) یا dss(A,B,C,D,E,Ts)\n"
                "مدل فضای حالت توصیفی E dx/dt = Ax + Bu؛ "
                "E وارون‌پذیر به فرم معمولی برمی‌گردد و E در "
                "ساختار می‌ماند. E تکین در تراز نیست.\n"
                "مثال: sys = dss(-2,2,1,0,2)",
                (-1, 1), CAT),
    }
