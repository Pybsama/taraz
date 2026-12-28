"""گام ۶۲۲ — هستهٔ محاسباتی PDE Toolbox (لاین ۲).

۲۴ نام مستند و غایب در آغاز لاین (builtin=4953):
decsg و initmesh و refinemesh و jigglemesh و pdetriq و
assema و assemb و assempde و elliptic و parabolic و
hyperbol و adaptmesh و pdeintrp و pdegrad و pdecgrad و
tri2grid و createpde و geometryFromEdges و generateMesh و
specifyCoefficients و specifyBoundaryCondition و solvepde و
interpolateSolution و evaluateGradient. قراردادها از
صفحه‌های رسمی MathWorks؛ انحراف‌ها D1 تا D8 در
fuzz622-fa.md. ثبت با glob خودکار ext_*.py؛ mr.py دست
نخورد و هیچ نام موجودی override نمی‌شود.
"""
import math


def register(H):
    np = H["np"]
    EvalError = H["EvalError"]
    as_array = H["as_array"]
    text_of = H["text_of"]
    CellArray = H["CellArray"]
    StructArray = H["StructArray"]
    StringArray = H["StringArray"]
    SparseArray = H["SparseArray"]
    multi_out = H["multi_out"]
    cat = "معادلات دیفرانسیل جزئی"

    def err(name, msg):
        raise EvalError(f"{name}: {msg}")

    def struct(d):
        return StructArray(list(d.keys()), [[dict(d)]])

    def field(v, key, default=None):
        if isinstance(v, StructArray) and v.data and \
                v.data[0] and isinstance(v.data[0][0], dict):
            return v.data[0][0].get(key, default)
        return default

    def is_handle(v):
        return type(v).__name__ == "FunctionHandle"

    def mat(name, v, what="ورودی"):
        if isinstance(v, SparseArray):
            v = v.full()
        if text_of(v) is not None or isinstance(
                v, (CellArray, StructArray, StringArray)) \
                or is_handle(v):
            err(name, f"{what} ماتریس عددی است")
        try:
            a = np.asarray(as_array(v), dtype=float)
        except Exception:
            err(name, f"{what} ماتریس عددی است")
        if a.ndim == 0:
            a = a.reshape(1, 1)
        if a.ndim != 2 or not np.all(np.isfinite(a)):
            err(name, f"{what} ماتریس عددی متناهی است")
        return a

    def scalar(name, v, what="ورودی"):
        a = mat(name, v, what)
        if a.size != 1:
            err(name, f"{what} اسکالر است")
        return float(a.ravel()[0])

    def col(x):
        return np.asarray(x, dtype=float).reshape(-1, 1)

    def one(x):
        return np.array([[float(x)]])

    def nv(name, args, allowed):
        out = {}
        if len(args) % 2:
            err(name, "جفت‌های نام-مقدار لازم است")
        for i in range(0, len(args), 2):
            k = text_of(args[i])
            if k is None or k.strip().lower() not in allowed:
                err(name, f"گزینهٔ ناشناخته: {k}")
            out[k.strip().lower()] = args[i + 1]
        return out

    # ---------- geometry / mesh ----------
    def decsg_impl(name, gd):
        # gd columns: [type; n; x...; y...] polygon/rect,
        # circle [1; xc; yc; r] approximated (D1)
        cols = []
        for j in range(gd.shape[1]):
            g = gd[:, j]
            typ = int(g[0])
            if typ in (2, 3):
                n = int(g[1])
                xs, ys = g[2:2 + n], g[2 + n:2 + 2 * n]
                pts = list(zip(xs, ys))
            elif typ == 1:
                xc, yc, r = g[1], g[2], g[3]
                th = np.linspace(0, 2 * math.pi, 65)[:-1]
                pts = list(zip(xc + r * np.cos(th),
                               yc + r * np.sin(th)))
            else:
                err(name, "نوع هندسهٔ پشتیبانی‌نشده (D1)")
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                cols.append([1, x1, y1, x2, y2, 1, 0])
        return np.array(cols, dtype=float).T

    def b_decsg(it, a):
        name = "decsg"
        if not 1 <= len(a) <= 3:
            err(name, "dl = decsg(gd,sf,ns)")
        gd = mat(name, a[0], "gd")
        if gd.shape[1] > 1:
            err(name, "فرمول مجموعه‌ای چندشکل در D1 است")
        return decsg_impl(name, gd)

    def bbox_of_dl(name, dl):
        if dl.shape[0] < 5:
            err(name, "ماتریس هندسهٔ تجزیه‌شده لازم است")
        xs = np.concatenate([dl[1], dl[3]])
        ys = np.concatenate([dl[2], dl[4]])
        return xs.min(), xs.max(), ys.min(), ys.max()

    def rect_mesh(x0, x1, y0, y1, h):
        nx = max(1, int(math.ceil((x1 - x0) / h)))
        ny = max(1, int(math.ceil((y1 - y0) / h)))
        xs = np.linspace(x0, x1, nx + 1)
        ys = np.linspace(y0, y1, ny + 1)
        p = np.array([[x, y] for y in ys for x in xs],
                     dtype=float).T

        def nid(ix, iy):
            return iy * (nx + 1) + ix + 1
        tris = []
        for iy in range(ny):
            for ix in range(nx):
                a_, b_ = nid(ix, iy), nid(ix + 1, iy)
                c_, d_ = nid(ix, iy + 1), nid(ix + 1, iy + 1)
                tris.append([a_, b_, d_, 1])
                tris.append([a_, d_, c_, 1])
        t = np.array(tris, dtype=float).T
        edges = []
        for ix in range(nx):
            edges.append([nid(ix, 0), nid(ix + 1, 0),
                          0, 1, 1, 1, 0])
        for iy in range(ny):
            edges.append([nid(nx, iy), nid(nx, iy + 1),
                          0, 1, 2, 1, 0])
        for ix in range(nx, 0, -1):
            edges.append([nid(ix, ny), nid(ix - 1, ny),
                          0, 1, 3, 1, 0])
        for iy in range(ny, 0, -1):
            edges.append([nid(0, iy), nid(0, iy - 1),
                          0, 1, 4, 1, 0])
        e = np.array(edges, dtype=float).T
        return p, e, t

    def b_initmesh(it, a):
        name = "initmesh"
        if not a:
            err(name, "[p,e,t] = initmesh(g,'Hmax',h)")
        dl = mat(name, a[0], "g")
        o = nv(name, a[1:], {"hmax", "hgrad", "jiggle",
                             "init", "mesher"})
        x0, x1, y0, y1 = bbox_of_dl(name, dl)
        h = scalar(name, o["hmax"], "Hmax") if "hmax" in o \
            else max(x1 - x0, y1 - y0) / 8
        if h <= 0:
            err(name, "Hmax مثبت است")
        p, e, t = rect_mesh(x0, x1, y0, y1, h)
        return multi_out(it, [p, e, t])

    def refine(p, e, t, u=None):
        p = p.copy()
        pts = [tuple(p[:, i]) for i in range(p.shape[1])]
        mid = {}

        def midpoint(i, j):
            key = (min(i, j), max(i, j))
            if key not in mid:
                pts.append(tuple((p[:, i] + p[:, j]) / 2))
                mid[key] = len(pts)  # 1-based
            return mid[key]
        tris = []
        for k in range(t.shape[1]):
            i, j, l = (int(t[0, k]) - 1, int(t[1, k]) - 1,
                       int(t[2, k]) - 1)
            mij = midpoint(i, j) - 1
            mjl = midpoint(j, l) - 1
            mli = midpoint(l, i) - 1
            sub = t[3, k] if t.shape[0] > 3 else 1
            for tri in [(i, mij, mli), (mij, j, mjl),
                        (mli, mjl, l), (mij, mjl, mli)]:
                tris.append([tri[0] + 1, tri[1] + 1,
                             tri[2] + 1, sub])
        p2 = np.array(pts, dtype=float).T
        t2 = np.array(tris, dtype=float).T
        if e is not None and e.size:
            edges = []
            for k in range(e.shape[1]):
                i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
                m = midpoint(i, j)
                for s_, e_ in [(i + 1, m), (m, j + 1)]:
                    row = e[:, k].copy()
                    row[0], row[1] = s_, e_
                    edges.append(row)
            e2 = np.array(edges, dtype=float).T
            # midpoints created by e already exist from t
            p2 = np.array(pts, dtype=float).T
        else:
            e2 = np.zeros((7, 0))
        if u is None:
            return p2, e2, t2
        u2 = np.zeros(p2.shape[1])
        u2[:len(u)] = u
        for (i, j), m in mid.items():
            u2[m - 1] = (u[i] + u[j]) / 2
        return p2, e2, t2, u2

    def b_refinemesh(it, a):
        name = "refinemesh"
        if len(a) not in (4, 5):
            err(name, "[p1,e1,t1] = refinemesh(g,p,e,t)")
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e") if mat(name, a[2]).size \
            else np.zeros((7, 0))
        t = mat(name, a[3], "t")
        if len(a) == 5:
            u = mat(name, a[4], "u").ravel(order="F")
            p2, e2, t2, u2 = refine(p, e, t, u)
            return multi_out(it, [p2, e2, t2, col(u2)])
        p2, e2, t2 = refine(p, e, t)
        return multi_out(it, [p2, e2, t2])

    def b_jigglemesh(it, a):
        name = "jigglemesh"
        if len(a) < 3:
            err(name, "p1 = jigglemesh(p,e,t,'Iter',n)")
        p = mat(name, a[0], "p").copy()
        e = mat(name, a[1], "e")
        t = mat(name, a[2], "t")
        o = nv(name, a[3:], {"opt", "iter"})
        iters = int(scalar(name, o["iter"], "Iter")) \
            if "iter" in o else 1
        boundary = set()
        if e.size:
            boundary = set(int(v) - 1 for v in
                           np.concatenate([e[0], e[1]]))
        nbrs = [set() for _ in range(p.shape[1])]
        for k in range(t.shape[1]):
            idx = [int(t[i, k]) - 1 for i in range(3)]
            for i in idx:
                nbrs[i].update(j for j in idx if j != i)
        for _ in range(iters):
            q = p.copy()
            for i in range(p.shape[1]):
                if i not in boundary and nbrs[i]:
                    q[:, i] = np.mean(
                        p[:, sorted(nbrs[i])], axis=1)
            p = q
        return p

    def tri_geom(p, t):
        idx = t[:3].astype(int) - 1
        x = p[0][idx]
        y = p[1][idx]
        # signed double area, b_i = y_j-y_k, c_i = x_k-x_j
        d = ((x[1] - x[0]) * (y[2] - y[0])
             - (x[2] - x[0]) * (y[1] - y[0]))
        b = np.array([y[1] - y[2], y[2] - y[0], y[0] - y[1]])
        c_ = np.array([x[2] - x[1], x[0] - x[2],
                       x[1] - x[0]])
        return idx, x, y, d, b, c_

    def b_pdetriq(it, a):
        name = "pdetriq"
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        idx, x, y, d, b, c_ = tri_geom(p, t)
        area = np.abs(d) / 2
        sides2 = np.zeros(t.shape[1])
        for i, j in [(0, 1), (1, 2), (2, 0)]:
            sides2 += (x[i] - x[j]) ** 2 + (y[i] - y[j]) ** 2
        q = 4 * math.sqrt(3) * area / sides2
        return q.reshape(1, -1)

    # ---------- assembly ----------
    def coeff(name, it, v, cent, nt, what):
        if is_handle(v):
            out = it.call_handle(
                v, [cent[0].reshape(1, -1),
                    cent[1].reshape(1, -1)], 1)
            arr = mat(name, out, what).ravel(order="F")
            if arr.size == 1:
                return np.full(nt, arr[0])
            if arr.size != nt:
                err(name, f"{what} اسکالر یا به‌شمار مثلث است")
            return arr
        arr = mat(name, v, what).ravel(order="F")
        if arr.size == 1:
            return np.full(nt, arr[0])
        if arr.size == nt:
            return arr
        err(name, f"{what} اسکالر یا به‌شمار مثلث است")

    def assemble(name, it, p, t, cv, av, fv):
        idx, x, y, d, b, c_ = tri_geom(p, t)
        nt = t.shape[1]
        cent = np.array([x.mean(axis=0), y.mean(axis=0)])
        cval = coeff(name, it, cv, cent, nt, "c")
        aval = coeff(name, it, av, cent, nt, "a")
        fval = coeff(name, it, fv, cent, nt, "f")
        n = p.shape[1]
        K = np.zeros((n, n))
        M = np.zeros((n, n))
        F = np.zeros(n)
        area = np.abs(d) / 2
        for k in range(nt):
            nodes = idx[:, k]
            ke = cval[k] / (2 * abs(d[k])) * (
                np.outer(b[:, k], b[:, k])
                + np.outer(c_[:, k], c_[:, k]))
            # c/(4A) with A=|d|/2  -> c/(2|d|)
            me = aval[k] * area[k] / 12 * (
                np.ones((3, 3)) + np.eye(3))
            fe = fval[k] * area[k] / 3 * np.ones(3)
            for i in range(3):
                F[nodes[i]] += fe[i]
                for j in range(3):
                    K[nodes[i], nodes[j]] += ke[i, j]
                    M[nodes[i], nodes[j]] += me[i, j]
        return K, M, F

    def b_assema(it, a):
        name = "assema"
        if len(a) != 5:
            err(name, "[K,M,F] = assema(p,t,c,a,f)")
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        K, M, F = assemble(name, it, p, t, a[2], a[3], a[4])
        return multi_out(it, [SparseArray(K), SparseArray(M),
                              col(F)])

    def boundary(name, bmat, p, e):
        n = p.shape[1]
        Q = np.zeros((n, n))
        G = np.zeros(n)
        Hm = np.zeros((n, n))
        R = np.zeros(n)
        if bmat is None or bmat.size == 0 or e.size == 0:
            return Q, G, Hm, R
        for k in range(e.shape[1]):
            seg = int(e[4, k]) - 1 if e.shape[0] > 4 else 0
            if seg < 0 or seg >= bmat.shape[1]:
                continue
            bc = bmat[:, seg]
            typ = int(bc[0])
            if bmat.shape[0] >= 4:
                v1, v2 = bc[2], bc[3]
            else:
                v1, v2 = bc[1], bc[2]
            i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
            L = float(np.hypot(*(p[:, i] - p[:, j])))
            em = L / 6 * np.array([[2.0, 1.0], [1.0, 2.0]])
            ev = L / 2 * np.ones(2)
            if typ == 0:  # Neumann q, g
                for ii, ni in enumerate((i, j)):
                    G[ni] += v2 * ev[ii]
                    for jj, nj in enumerate((i, j)):
                        Q[ni, nj] += v1 * em[ii, jj]
            else:  # Dirichlet h, r
                for ii, ni in enumerate((i, j)):
                    R[ni] += v2 * ev[ii]
                    for jj, nj in enumerate((i, j)):
                        Hm[ni, nj] += v1 * em[ii, jj]
        return Q, G, Hm, R

    def b_assemb(it, a):
        name = "assemb"
        if len(a) != 3:
            err(name, "[Q,G,H,R] = assemb(b,p,e)")
        bmat = mat(name, a[0], "b") if mat(name, a[0]).size \
            else np.zeros((0, 0))
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e")
        Q, G, Hm, R = boundary(name, bmat, p, e)
        return multi_out(it, [SparseArray(Q), col(G),
                              SparseArray(Hm), col(R)])

    def solve_dirichlet(K, F, Hm, R):
        n = len(F)
        u = np.zeros(n)
        diag = np.diag(Hm)
        fixed = np.abs(diag) > 0
        if np.any(fixed):
            u[fixed] = R[fixed] / diag[fixed]
        free = ~fixed
        if np.any(free):
            rhs = F[free] - K[np.ix_(free, fixed)] @ u[fixed]
            u[free] = np.linalg.solve(
                K[np.ix_(free, free)], rhs)
        return u, fixed

    def elliptic_solve(name, it, bmat, p, e, t, cv, av, fv):
        K, M, F = assemble(name, it, p, t, cv, av, fv)
        Q, G, Hm, R = boundary(name, bmat, p, e)
        u, _ = solve_dirichlet(K + M + Q, F + G, Hm, R)
        return u

    def parse_b(name, v):
        m = mat(name, v, "b")
        return m if m.size else np.zeros((0, 0))

    def b_assempde(it, a):
        name = "assempde"
        if len(a) == 7 and isinstance(a[0], SparseArray):
            err(name, "صورت K,M,F در D3 است")
        if len(a) != 7:
            err(name, "u = assempde(b,p,e,t,c,a,f)")
        bmat = parse_b(name, a[0])
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e")
        t = mat(name, a[3], "t")
        # requested outputs unknown here; solve form is the
        # documented single-output use, assembly via assema
        u = elliptic_solve(name, it, bmat, p, e, t,
                           a[4], a[5], a[6])
        return col(u)

    def b_elliptic(it, a):
        name = "elliptic"
        if len(a) != 7:
            err(name, "u = elliptic(b,p,e,t,c,a,f)")
        bmat = parse_b(name, a[0])
        p = mat(name, a[1], "p")
        e = mat(name, a[2], "e")
        t = mat(name, a[3], "t")
        return col(elliptic_solve(name, it, bmat, p, e, t,
                                  a[4], a[5], a[6]))

    def time_solve(name, it, a, second_order):
        # parabolic(u0,tlist,b,p,e,t,c,a,f,d)
        # hyperbol(u0,ut0,tlist,b,p,e,t,c,a,f,d)
        off = 1 if second_order else 0
        u0v = a[0]
        ut0v = a[1] if second_order else None
        tlist = mat(name, a[1 + off], "tlist").ravel(
            order="F")
        bmat = parse_b(name, a[2 + off])
        p = mat(name, a[3 + off], "p")
        e = mat(name, a[4 + off], "e")
        t = mat(name, a[5 + off], "t")
        cv, av, fv, dv = a[6 + off:10 + off]
        K, Ma, F = assemble(name, it, p, t, cv, av, fv)
        K = K + Ma
        _, Md, _ = assemble(name, it, p, t, 0.0, dv, 0.0)
        Q, G, Hm, R = boundary(name, bmat, p, e)
        K = K + Q
        F = F + G
        n = p.shape[1]
        diag = np.diag(Hm)
        fixed = np.abs(diag) > 0
        free = ~fixed
        u_dir = np.zeros(n)
        if np.any(fixed):
            u_dir[fixed] = R[fixed] / diag[fixed]

        def vec_of(v):
            if is_handle(v):
                out = it.call_handle(
                    v, [p[0].reshape(1, -1),
                        p[1].reshape(1, -1)], 1)
                return mat(name, out).ravel(order="F")
            arr = mat(name, v).ravel(order="F")
            return np.full(n, arr[0]) if arr.size == 1 \
                else arr
        u0 = vec_of(u0v)
        u0[fixed] = u_dir[fixed]
        from scipy.linalg import expm
        Kf = K[np.ix_(free, free)]
        Mf = Md[np.ix_(free, free)]
        rhs = F[free] - K[np.ix_(free, fixed)] @ u_dir[fixed]
        Minv = np.linalg.inv(Mf)
        out = np.zeros((n, len(tlist)))
        if not second_order:
            A = -Minv @ Kf
            bvec = Minv @ rhs
            # steady state for affine term
            try:
                us = np.linalg.solve(Kf, rhs)
            except np.linalg.LinAlgError:
                us = np.zeros(int(free.sum()))
            y = u0[free] - us
            tprev = tlist[0]
            for i, tt in enumerate(tlist):
                if tt > tprev:
                    y = expm(A * (tt - tprev)) @ y
                    tprev = tt
                out[free, i] = us + y
                out[fixed, i] = u_dir[fixed]
        else:
            ut0 = vec_of(ut0v)
            m = int(free.sum())
            A = np.zeros((2 * m, 2 * m))
            A[:m, m:] = np.eye(m)
            A[m:, :m] = -Minv @ Kf
            bvec = np.concatenate([np.zeros(m), Minv @ rhs])
            try:
                us = np.linalg.solve(Kf, rhs)
            except np.linalg.LinAlgError:
                us = np.zeros(m)
            y = np.concatenate([u0[free] - us, ut0[free]])
            tprev = tlist[0]
            for i, tt in enumerate(tlist):
                if tt > tprev:
                    y = expm(A * (tt - tprev)) @ y
                    tprev = tt
                out[free, i] = us + y[:m]
                out[fixed, i] = u_dir[fixed]
        return out

    def b_parabolic(it, a):
        if len(a) != 10:
            err("parabolic",
                "u = parabolic(u0,tlist,b,p,e,t,c,a,f,d)")
        return time_solve("parabolic", it, a, False)

    def b_hyperbol(it, a):
        if len(a) != 11:
            err("hyperbol",
                "u = hyperbol(u0,ut0,tlist,b,p,e,t,c,a,f,d)")
        return time_solve("hyperbol", it, a, True)

    def b_adaptmesh(it, a):
        name = "adaptmesh"
        if len(a) < 5:
            err(name, "[p,e,t,u] = adaptmesh(g,b,c,a,f)")
        dl = mat(name, a[0], "g")
        bmat = parse_b(name, a[1])
        o = nv(name, a[5:], {"nsol", "maxiter", "maxt",
                             "hmax", "tripick"})
        x0, x1, y0, y1 = bbox_of_dl(name, dl)
        h = scalar(name, o["hmax"], "Hmax") if "hmax" in o \
            else max(x1 - x0, y1 - y0) / 4
        maxiter = int(scalar(name, o["maxiter"], "Maxiter")) \
            if "maxiter" in o else 3
        maxt = int(scalar(name, o["maxt"], "Maxt")) \
            if "maxt" in o else 100000
        p, e, t = rect_mesh(x0, x1, y0, y1, h)
        u = None
        for itn in range(maxiter + 1):
            u = elliptic_solve(name, it, bmat, p, e, t,
                               a[2], a[3], a[4])
            if t.shape[1] >= maxt or itn == maxiter:
                break
            p, e, t = refine(p, e, t)
        return multi_out(it, [p, e, t, col(u)])

    # ---------- interpolation / gradients ----------
    def b_pdeintrp(it, a):
        name = "pdeintrp"
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[2], "u").ravel(order="F")
        idx = t[:3].astype(int) - 1
        return u[idx].mean(axis=0).reshape(1, -1)

    def grads(p, t, u):
        idx, x, y, d, b, c_ = tri_geom(p, t)
        ux = np.sum(b * u[idx], axis=0) / d
        uy = np.sum(c_ * u[idx], axis=0) / d
        return ux, uy

    def b_pdegrad(it, a):
        name = "pdegrad"
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[2], "u").ravel(order="F")
        ux, uy = grads(p, t, u)
        return multi_out(it, [ux.reshape(1, -1),
                              uy.reshape(1, -1)])

    def b_pdecgrad(it, a):
        name = "pdecgrad"
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[3], "u").ravel(order="F")
        idx, x, y, d, b, c_ = tri_geom(p, t)
        cent = np.array([x.mean(axis=0), y.mean(axis=0)])
        cval = coeff(name, it, a[2], cent, t.shape[1], "c")
        ux, uy = grads(p, t, u)
        return multi_out(it, [(cval * ux).reshape(1, -1),
                              (cval * uy).reshape(1, -1)])

    def locate(p, t, xq, yq):
        idx = t[:3].astype(int) - 1
        tri_pts = p[:, idx]  # 2 x 3 x nt
        out_k = np.full(len(xq), -1, dtype=int)
        bary = np.zeros((len(xq), 3))
        for i in range(len(xq)):
            A = tri_pts[:, 1:, :] - tri_pts[:, :1, :]
            rhs = np.array([xq[i], yq[i]])[:, None] \
                - tri_pts[:, 0, :]
            det = A[0, 0] * A[1, 1] - A[0, 1] * A[1, 0]
            with np.errstate(divide="ignore",
                             invalid="ignore"):
                l1 = (rhs[0] * A[1, 1] - rhs[1] * A[0, 1]) / det
                l2 = (A[0, 0] * rhs[1] - A[1, 0] * rhs[0]) / det
            l0 = 1 - l1 - l2
            ok = (l0 >= -1e-10) & (l1 >= -1e-10) \
                & (l2 >= -1e-10)
            ks = np.where(ok)[0]
            if len(ks):
                k = int(ks[0])
                out_k[i] = k
                bary[i] = [l0[k], l1[k], l2[k]]
        return out_k, bary

    def interp_at(p, t, u, xq, yq):
        ks, bary = locate(p, t, xq, yq)
        idx = t[:3].astype(int) - 1
        vals = np.full(len(xq), np.nan)
        for i, k in enumerate(ks):
            if k >= 0:
                vals[i] = bary[i] @ u[idx[:, k]]
        return vals, ks

    def b_tri2grid(it, a):
        name = "tri2grid"
        if len(a) != 5:
            err(name, "ug = tri2grid(p,t,u,x,y)")
        p = mat(name, a[0], "p")
        t = mat(name, a[1], "t")
        u = mat(name, a[2], "u").ravel(order="F")
        xs = mat(name, a[3], "x").ravel(order="F")
        ys = mat(name, a[4], "y").ravel(order="F")
        X, Y = np.meshgrid(xs, ys)
        vals, _ = interp_at(p, t, u, X.ravel(), Y.ravel())
        return vals.reshape(len(ys), len(xs))

    # ---------- modern model workflow ----------
    def model_dict(v):
        if isinstance(v, StructArray) and v.data and \
                v.data[0]:
            return dict(v.data[0][0])
        err("createpde", "مدل PDE لازم است")

    def b_createpde(it, a):
        name = "createpde"
        n = int(scalar(name, a[0], "N")) if a else 1
        return struct({
            "NumPDE": one(n),
            "Geometry": np.zeros((0, 0)),
            "Mesh": np.zeros((0, 0)),
            "Coefficients": struct({
                "m": one(0), "d": one(0), "c": one(1),
                "a": one(0), "f": one(0)}),
            "DirichletEdges": np.zeros((0, 0)),
            "DirichletU": one(0),
            "NeumannEdges": np.zeros((0, 0)),
            "NeumannQ": one(0), "NeumannG": one(0),
            "MeshHmax": np.zeros((0, 0)),
        })

    def b_geometry_from_edges(it, a):
        name = "geometryFromEdges"
        if len(a) != 2:
            err(name, "geometryFromEdges(model,dl)")
        d = model_dict(a[0])
        dl = mat(name, a[1], "dl")
        d["Geometry"] = dl
        d["NumEdges"] = one(dl.shape[1])
        verts = np.unique(np.concatenate(
            [dl[1:3].T, dl[3:5].T]), axis=0)
        d["Vertices"] = verts.T
        return struct(d)

    def b_generate_mesh(it, a):
        name = "generateMesh"
        if not a:
            err(name, "mesh = generateMesh(model,'Hmax',h)")
        d = model_dict(a[0])
        o = nv(name, a[1:], {"hmax", "hmin",
                             "geometricorder", "hgrad"})
        dl = d.get("Geometry")
        if dl is None or np.asarray(dl).size == 0:
            err(name, "نخست هندسه لازم است")
        x0, x1, y0, y1 = bbox_of_dl(name, np.asarray(dl))
        h = scalar(name, o["hmax"], "Hmax") if "hmax" in o \
            else max(x1 - x0, y1 - y0) / 10
        order = "quadratic"
        if "geometricorder" in o:
            order = text_of(o["geometricorder"]).strip().lower()
        p, e, t = rect_mesh(x0, x1, y0, y1, h)
        if order == "linear":
            elements = t[:3]
            nodes = p
        elif order == "quadratic":
            # add edge midpoints: elements 6 x nt
            pts = [tuple(p[:, i]) for i in range(p.shape[1])]
            mid = {}

            def midpoint(i, j):
                key = (min(i, j), max(i, j))
                if key not in mid:
                    pts.append(tuple((p[:, i] + p[:, j]) / 2))
                    mid[key] = len(pts)
                return mid[key]
            elems = []
            for k in range(t.shape[1]):
                i, j, l = (int(t[0, k]) - 1, int(t[1, k]) - 1,
                           int(t[2, k]) - 1)
                elems.append([i + 1, j + 1, l + 1,
                              midpoint(i, j), midpoint(j, l),
                              midpoint(l, i)])
            nodes = np.array(pts, dtype=float).T
            elements = np.array(elems, dtype=float).T
        else:
            err(name, "GeometricOrder خطی یا درجهٔ دوم است")
        mesh = struct({"Nodes": nodes, "Elements": elements,
                       "MaxElementSize": one(h)})
        d["Mesh"] = mesh
        d["MeshHmax"] = one(h)
        d["Nodes"] = nodes
        d["Elements"] = elements
        d["MaxElementSize"] = one(h)
        return struct(d)

    def b_specify_coefficients(it, a):
        name = "specifyCoefficients"
        d = model_dict(a[0])
        o = nv(name, a[1:], {"m", "d", "c", "a", "f",
                             "face", "edge", "vertex"})
        coef = {}
        old = d.get("Coefficients")
        for k in ("m", "d", "c", "a", "f"):
            coef[k] = field(old, k, one(0))
            if k in o:
                coef[k] = o[k]
        d["Coefficients"] = struct(coef)
        return struct(d)

    def b_specify_bc(it, a):
        name = "specifyBoundaryCondition"
        if len(a) < 2:
            err(name, "specifyBoundaryCondition(model,type,...)")
        d = model_dict(a[0])
        typ = text_of(a[1])
        if typ is None:
            err(name, "نوع شرط مرزی رشته است")
        typ = typ.strip().lower()
        o = nv(name, a[2:], {"edge", "face", "u", "q", "g",
                             "h", "r", "vectorized"})
        edges = mat(name, o.get("edge", np.zeros((0, 0))),
                    "Edge").ravel(order="F")
        if typ == "dirichlet":
            d["DirichletEdges"] = edges.reshape(1, -1)
            d["DirichletU"] = o.get("u", one(0))
        elif typ == "neumann":
            d["NeumannEdges"] = edges.reshape(1, -1)
            d["NeumannQ"] = o.get("q", one(0))
            d["NeumannG"] = o.get("g", one(0))
        else:
            err(name, "نوع dirichlet یا neumann است")
        return struct(d)

    def b_solvepde(it, a):
        name = "solvepde"
        d = model_dict(a[0])
        dl = np.asarray(d.get("Geometry"), dtype=float)
        if dl.size == 0:
            err(name, "نخست هندسه لازم است")
        x0, x1, y0, y1 = bbox_of_dl(name, dl)
        hmax = d.get("MeshHmax")
        h = float(np.asarray(hmax).ravel()[0]) \
            if hmax is not None and np.asarray(hmax).size \
            else max(x1 - x0, y1 - y0) / 10
        p, e, t = rect_mesh(x0, x1, y0, y1, h)
        coef = d.get("Coefficients")
        cv = field(coef, "c", one(1))
        av = field(coef, "a", one(0))
        fv = field(coef, "f", one(0))
        K, M, F = assemble(name, it, p, t, cv, av, fv)
        # boundary conditions by edge id
        n = p.shape[1]
        Q = np.zeros((n, n))
        G = np.zeros(n)
        Hm = np.zeros((n, n))
        R = np.zeros(n)

        def bc_value(v, xs, ys):
            if is_handle(v):
                out = it.call_handle(
                    v, [xs.reshape(1, -1), ys.reshape(1, -1)], 1)
                arr = mat(name, out).ravel(order="F")
                return np.full(len(xs), arr[0]) \
                    if arr.size == 1 else arr
            return np.full(len(xs), scalar(name, v))

        dedges = np.asarray(d.get("DirichletEdges"),
                            dtype=float).ravel()
        nedges = np.asarray(d.get("NeumannEdges"),
                            dtype=float).ravel()
        for k in range(e.shape[1]):
            seg = int(e[4, k])
            i, j = int(e[0, k]) - 1, int(e[1, k]) - 1
            L = float(np.hypot(*(p[:, i] - p[:, j])))
            em = L / 6 * np.array([[2.0, 1.0], [1.0, 2.0]])
            if seg in dedges:
                uv = bc_value(d.get("DirichletU", one(0)),
                              p[0, [i, j]], p[1, [i, j]])
                for ii, ni in enumerate((i, j)):
                    R[ni] += L / 2 * uv[ii]
                    for jj, nj in enumerate((i, j)):
                        Hm[ni, nj] += em[ii, jj]
            if seg in nedges:
                qv = bc_value(d.get("NeumannQ", one(0)),
                              p[0, [i, j]], p[1, [i, j]])
                gv = bc_value(d.get("NeumannG", one(0)),
                              p[0, [i, j]], p[1, [i, j]])
                for ii, ni in enumerate((i, j)):
                    G[ni] += L / 2 * gv[ii]
                    for jj, nj in enumerate((i, j)):
                        Q[ni, nj] += qv[ii] * em[ii, jj]
        u, _ = solve_dirichlet(K + M + Q, F + G, Hm, R)
        ux, uy = grads(p, t, u)
        # nodal averaged gradients
        gx = np.zeros(n)
        gy = np.zeros(n)
        cnt = np.zeros(n)
        idx = t[:3].astype(int) - 1
        for k in range(t.shape[1]):
            for node in idx[:, k]:
                gx[node] += ux[k]
                gy[node] += uy[k]
                cnt[node] += 1
        mesh = struct({"Nodes": p, "Elements": t[:3],
                       "MaxElementSize": one(h)})
        return struct({
            "NodalSolution": col(u),
            "XGradients": col(gx / np.maximum(cnt, 1)),
            "YGradients": col(gy / np.maximum(cnt, 1)),
            "Mesh": mesh,
            "pdeP": p, "pdeT": t,
        })

    def query_points(name, a, start):
        if len(a) == start + 1:
            loc = mat(name, a[start], "locations")
            return loc[0], loc[1], loc.shape
        xq = mat(name, a[start], "xq")
        yq = mat(name, a[start + 1], "yq")
        return xq.ravel(order="F"), yq.ravel(order="F"), \
            xq.shape

    def b_interpolate_solution(it, a):
        name = "interpolateSolution"
        p = field(a[0], "pdeP")
        t = field(a[0], "pdeT")
        u = np.asarray(field(a[0], "NodalSolution"),
                       dtype=float).ravel(order="F")
        if p is None:
            err(name, "نتایج solvepde لازم است")
        xq, yq, shape = query_points(name, a, 1)
        vals, _ = interp_at(np.asarray(p), np.asarray(t),
                            u, xq, yq)
        return vals.reshape(shape, order="F")

    def b_evaluate_gradient(it, a):
        name = "evaluateGradient"
        p = np.asarray(field(a[0], "pdeP"), dtype=float)
        t = np.asarray(field(a[0], "pdeT"), dtype=float)
        u = np.asarray(field(a[0], "NodalSolution"),
                       dtype=float).ravel(order="F")
        if p.size == 0:
            err(name, "نتایج solvepde لازم است")
        xq, yq, shape = query_points(name, a, 1)
        ks, _ = locate(p, t, xq, yq)
        ux, uy = grads(p, t, u)
        gx = np.where(ks >= 0, ux[np.maximum(ks, 0)], np.nan)
        gy = np.where(ks >= 0, uy[np.maximum(ks, 0)], np.nan)
        return multi_out(it, [gx.reshape(shape, order="F"),
                              gy.reshape(shape, order="F")])

    S = {}

    def reg(name, fn, help_text, arity=(-1, 1)):
        S[name] = (fn, help_text, arity, cat)

    reg("decsg", b_decsg,
        "dl = decsg(gd,sf,ns)\nهندسهٔ تجزیه‌شده از توصیف "
        "هندسهٔ CSG.\nمثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " s=size(dl,2)", (-1, 1))
    reg("initmesh", b_initmesh,
        "[p,e,t] = initmesh(g,'Hmax',h)\nمش مثلثی آغازین "
        "هندسهٔ دوبعدی.\nمثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5); s=size(t,2)",
        (-1, 3))
    reg("refinemesh", b_refinemesh,
        "[p1,e1,t1] = refinemesh(g,p,e,t)\nپالایش منظم مش: "
        "هر مثلث چهار مثلث.\nمثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',1);"
        " [p1,e1,t1]=refinemesh(dl,p,e,t); s=size(t1,2)",
        (-1, 4))
    reg("jigglemesh", b_jigglemesh,
        "p1 = jigglemesh(p,e,t,'Iter',n)\nبهبود کیفیت مش با "
        "جابه‌جایی گره‌های درونی.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " p1=jigglemesh(p,e,t); s=p1(1,1)", (-1, 1))
    reg("pdetriq", b_pdetriq,
        "q = pdetriq(p,t)\nکیفیت مثلث‌های مش در بازهٔ [0,1].\n"
        "مثال: q=pdetriq([0 1 0.5;0 0 sqrt(3)/2],[1;2;3;1]);"
        " s=q", (2, 1))
    reg("assema", b_assema,
        "[K,M,F] = assema(p,t,c,a,f)\nمونتاژ انتگرال‌های "
        "سطحی PDE بیضوی.\n"
        "مثال: [K,M,F]=assema([0 1 0;0 0 1],[1;2;3;1],1,0,1);"
        " s=F(1)", (5, 3))
    reg("assemb", b_assemb,
        "[Q,G,H,R] = assemb(b,p,e)\nمونتاژ انتگرال‌های مرزی "
        "شرایط مرزی.\n"
        "مثال: [Q,G,H,R]=assemb([1;1;1;0],[0 1;0 0],"
        "[1;2;0;1;1;1;0]); s=R(1)", (3, 4))
    reg("assempde", b_assempde,
        "u = assempde(b,p,e,t,c,a,f)\nمونتاژ و حل PDE بیضوی "
        "با شرایط مرزی.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " u=assempde([1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0],"
        "p,e,t,1,0,1); s=max(u)", (7, 1))
    reg("elliptic", b_elliptic,
        "u = elliptic(b,p,e,t,c,a,f)\nحل PDE بیضوی "
        "-div(c grad u)+a u=f.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " u=elliptic([1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0],"
        "p,e,t,1,0,1); s=max(u)", (7, 1))
    reg("parabolic", b_parabolic,
        "u = parabolic(u0,tlist,b,p,e,t,c,a,f,d)\nحل PDE "
        "سهموی d du/dt-div(c grad u)+a u=f.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " u=parabolic(ones(size(p,2),1),[0 0.1],"
        "[1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0],p,e,t,1,0,0,1);"
        " s=u(5,2)", (10, 1))
    reg("hyperbol", b_hyperbol,
        "u = hyperbol(u0,ut0,tlist,b,p,e,t,c,a,f,d)\nحل PDE "
        "هذلولی d d2u/dt2-div(c grad u)+a u=f.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t]=initmesh(dl,'Hmax',0.5);"
        " u=hyperbol(ones(size(p,2),1),zeros(size(p,2),1),"
        "[0 0.1],[1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0],"
        "p,e,t,1,0,0,1); s=u(5,2)", (11, 1))
    reg("adaptmesh", b_adaptmesh,
        "[p,e,t,u] = adaptmesh(g,b,c,a,f,'Maxiter',n)\nحل "
        "تطبیقی PDE بیضوی با پالایش مش.\n"
        "مثال: dl=decsg([3;4;0;1;1;0;0;0;1;1]);"
        " [p,e,t,u]=adaptmesh(dl,"
        "[1 1 1 1;1 1 1 1;1 1 1 1;0 0 0 0],1,0,1,"
        "'Maxiter',1); s=max(u)", (-1, 4))
    reg("pdeintrp", b_pdeintrp,
        "uout = pdeintrp(p,t,u)\nدرون‌یابی حل گرهی در مرکز "
        "مثلث‌ها.\nمثال: s=pdeintrp([0 1 0;0 0 1],"
        "[1;2;3;1],[0;3;6])", (3, 1))
    reg("pdegrad", b_pdegrad,
        "[ux,uy] = pdegrad(p,t,u)\nگرادیان حل در مرکز "
        "مثلث‌ها.\nمثال: [ux,uy]=pdegrad([0 1 0;0 0 1],"
        "[1;2;3;1],[0;1;2]); s=ux+uy", (3, 2))
    reg("pdecgrad", b_pdecgrad,
        "[qx,qy] = pdecgrad(p,t,c,u)\nشار c*grad(u) در مرکز "
        "مثلث‌ها.\nمثال: [qx,qy]=pdecgrad([0 1 0;0 0 1],"
        "[1;2;3;1],2,[0;1;2]); s=qx+qy", (4, 2))
    reg("tri2grid", b_tri2grid,
        "ug = tri2grid(p,t,u,x,y)\nدرون‌یابی حل مثلثی روی "
        "شبکهٔ مستطیلی.\n"
        "مثال: ug=tri2grid([0 1 0;0 0 1],[1;2;3;1],"
        "[0;1;2],0.25,0.25); s=ug", (5, 1))
    reg("createpde", b_createpde,
        "model = createpde(N)\nساخت مدل PDE برای N معادله.\n"
        "مثال: model=createpde(1); s=model.NumPDE", (-1, 1))
    reg("geometryFromEdges", b_geometry_from_edges,
        "geometryFromEdges(model,dl)\nچسباندن هندسهٔ "
        "تجزیه‌شده به مدل.\n"
        "مثال: model=createpde();"
        " model=geometryFromEdges(model,"
        "decsg([3;4;0;1;1;0;0;0;1;1])); s=model.NumEdges",
        (2, 1))
    reg("generateMesh", b_generate_mesh,
        "mesh = generateMesh(model,'Hmax',h)\nتولید مش مدل "
        "PDE.\nمثال: model=createpde();"
        " model=geometryFromEdges(model,"
        "decsg([3;4;0;1;1;0;0;0;1;1]));"
        " mesh=generateMesh(model,'Hmax',0.5,"
        "'GeometricOrder','linear'); s=size(mesh.Nodes,2)",
        (-1, 1))
    reg("specifyCoefficients", b_specify_coefficients,
        "specifyCoefficients(model,'m',m,'d',d,'c',c,'a',a,"
        "'f',f)\nتعیین ضرایب معادلهٔ مدل.\n"
        "مثال: model=createpde();"
        " model=specifyCoefficients(model,'m',0,'d',0,'c',1,"
        "'a',0,'f',1); s=model.Coefficients.c", (-1, 1))
    reg("specifyBoundaryCondition", b_specify_bc,
        "specifyBoundaryCondition(model,'dirichlet','Edge',"
        "edges,'u',u)\nتعیین شرط مرزی مدل.\n"
        "مثال: model=createpde();"
        " model=specifyBoundaryCondition(model,'dirichlet',"
        "'Edge',1:4,'u',0); s=model.DirichletU", (-1, 1))
    reg("solvepde", b_solvepde,
        "results = solvepde(model)\nحل PDE ایستای مدل با "
        "المان محدود.\n"
        "مثال: model=createpde();"
        " model=geometryFromEdges(model,"
        "decsg([3;4;0;1;1;0;0;0;1;1]));"
        " model=generateMesh(model,'Hmax',0.25,"
        "'GeometricOrder','linear');"
        " model=specifyCoefficients(model,'m',0,'d',0,'c',1,"
        "'a',0,'f',1);"
        " model=specifyBoundaryCondition(model,'dirichlet',"
        "'Edge',1:4,'u',0);"
        " results=solvepde(model);"
        " s=max(results.NodalSolution)", (1, 1))
    reg("interpolateSolution", b_interpolate_solution,
        "uintrp = interpolateSolution(results,xq,yq)\n"
        "درون‌یابی حل در نقاط پرس‌وجو.\n"
        "مثال: model=createpde();"
        " model=geometryFromEdges(model,"
        "decsg([3;4;0;1;1;0;0;0;1;1]));"
        " model=generateMesh(model,'Hmax',0.5,"
        "'GeometricOrder','linear');"
        " model=specifyCoefficients(model,'m',0,'d',0,'c',1,"
        "'a',0,'f',1);"
        " model=specifyBoundaryCondition(model,'dirichlet',"
        "'Edge',1:4,'u',0);"
        " results=solvepde(model);"
        " s=interpolateSolution(results,0.5,0.5)", (-1, 1))
    reg("evaluateGradient", b_evaluate_gradient,
        "[gx,gy] = evaluateGradient(results,xq,yq)\n"
        "گرادیان حل در نقاط پرس‌وجو.\n"
        "مثال: model=createpde();"
        " model=geometryFromEdges(model,"
        "decsg([3;4;0;1;1;0;0;0;1;1]));"
        " model=generateMesh(model,'Hmax',0.5,"
        "'GeometricOrder','linear');"
        " model=specifyCoefficients(model,'m',0,'d',0,'c',1,"
        "'a',0,'f',1);"
        " model=specifyBoundaryCondition(model,'dirichlet',"
        "'Edge',1:4,'u',0);"
        " results=solvepde(model);"
        " [gx,gy]=evaluateGradient(results,0.25,0.5); s=gx",
        (-1, 2))
    return S
