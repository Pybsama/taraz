#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 709 Sensor Fusion compatibility (Lane 1).

Closes/half-closes D1-D8 of fuzz706-fa.md in
ext_compat709.py: 8 new documented names (absence
verified against mr.BUILTINS at 5596 before building)
and 20 overrides.  Contracts from official MathWorks
pages: assignmunkres uint32 L-by-2/P-by-1 outputs,
assignsd desiredGap/maxIterations/algorithm and uint32
assignments, fusexcov scalar crossCovFactor, trackFuser
StateFusion 'Cross' default and det/trace intersection
criterion, trackHistoryLogic init/hit/miss/output/
checkConfirmation/checkDeletion with most-recent-first
history, trackScoreLogic init score
log(pd*beta*volume/pfa) from documented 11.6699 and
4.6444, trackingScenario UpdateRate 10 / StopTime Inf /
InitialAdvance 'Zero', platform adding to Platforms.
Labelled guesses: lexicographic tie-breaking, fusecovint
default criterion 'det', crossCovFactor formula and
default, score hit/miss formulas, GOSPA defaults from
the Simulink block page, linear geoTrajectory
interpolation.  Seeded fuzz (three seeds) against
independent brute-force enumeration, GLS and grid
references.  In test_fuzz706.py the D1/D2/D3/D5/D6/D8
pins were removed (they now pass; fuzz706 basket
re-run: cases=360 elements=7380 mismatches=0) and the
D4/D7 pins remain.  Remainder pins D1-D8 below.
"""
import itertools
import math
import random
import unittest

import numpy as np

import mr

NEW = ("checkConfirmation checkDeletion hit miss output "
       "pose plotTrack trackPlotter").split()
OVERRIDES = ("assignmunkres assignjv assignauction "
             "assignkbest assignsd assignkbestsd "
             "fusecovint fusexcov init advance restart "
             "detect lookupPose trackOSPAMetric "
             "trackGOSPAMetric trackFuser "
             "trackingScenario platform "
             "kinematicTrajectory geoTrajectory").split()
REJECTED = ("assign2d assign3d assignmentcost ospa gospa "
            "trackMetrics assignmentMetrics ospaMetric "
            "gospaMetric trackSwitchMetrics "
            "detectionMetrics clutterGenerator "
            "sensorDataGenerator radarSensor assignMunkres "
            "assignJV assignAuction fuseCovInt "
            "trackOspaMetric trackingscenario theaterplot "
            "assignHungarian hungarian munkres "
            "jonkerVolgenant covarianceIntersection "
            "covarianceUnion").split()


def env(src):
    return mr.run_source(src).env


def get(e, key="s"):
    return np.asarray(e[key], dtype=float)


def lit(a):
    a = np.asarray(a, dtype=float)
    rows = []
    for row in np.atleast_2d(a):
        rows.append(" ".join(
            "Inf" if np.isinf(v) else repr(float(v))
            for v in row))
    return "[" + ";".join(rows) + "]"


def brute_assign(cost, rcost, ccost):
    """(total, lex row decisions) for every matching;
    decision = column index, or n for unassigned."""
    m, n = cost.shape
    sols = []

    def rec(i, used, decisions, tot):
        if i == m:
            uc = [j for j in range(n) if j not in used]
            sols.append((tot + sum(ccost[j] for j in uc),
                         tuple(decisions)))
            return
        rec(i + 1, used, decisions + [n], tot + rcost[i])
        for j in range(n):
            if j not in used and math.isfinite(cost[i, j]):
                rec(i + 1, used | {j}, decisions + [j],
                    tot + cost[i, j])

    rec(0, set(), [], 0.0)
    return sols


def brute_sd_total(cost):
    dims = cost.shape
    entities = [(d, i) for d in range(len(dims))
                for i in range(1, dims[d])]
    tuples = []
    for idx in itertools.product(*[range(s) for s in dims]):
        if all(i == 0 for i in idx):
            continue
        if not math.isfinite(cost[idx]):
            continue
        cover = frozenset((d, idx[d])
                          for d in range(len(dims))
                          if idx[d] > 0)
        tuples.append((idx, cover, float(cost[idx])))
    best = [math.inf]

    def rec(uncovered, tot):
        # no pruning: tuple costs may be negative
        if not uncovered:
            best[0] = min(best[0], tot)
            return
        e = min(uncovered)
        for _idx, cover, c in tuples:
            if e in cover and cover <= uncovered:
                rec(uncovered - cover, tot + c)

    rec(frozenset(entities), 0.0)
    return best[0]


def grid_ci(covs, criterion):
    invs = [np.linalg.inv(c) for c in covs]
    best = None
    for w in np.linspace(0.0, 1.0, 4001):
        p = np.linalg.inv(w * invs[0] + (1 - w) * invs[1])
        v = np.trace(p) if criterion == "trace" \
            else np.linalg.slogdet(p)[1]
        if best is None or v < best[0]:
            best = (v, p)
    return best[1]


class TestCompat709(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NEW), 8)
        self.assertEqual(len(OVERRIDES), 20)
        for n in NEW + OVERRIDES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 27)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NEW + OVERRIDES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # D1 auction tie outcome; D3 uint32 + empty 0x0
        e = env("[a,u,v]=assignauction([1 1;1 1],10); "
                "s=a; [a2,u2,v2]=assignmunkres([1],10); "
                "w=size(u2); t=class(a2);")
        np.testing.assert_allclose(get(e), [[1, 2], [2, 1]])
        np.testing.assert_allclose(get(e, "w").ravel(),
                                   [0, 0])
        self.assertEqual(e["t"], "uint32")
        # D2 exact MILP at the old cap: 8x8x8 ones
        e = env("cm=ones(8,8,8); [a,c,g]=assignsd(cm); "
                "s=[c g]; t=class(a);")
        np.testing.assert_allclose(get(e).ravel(), [7, 0])
        self.assertEqual(e["t"], "uint32")
        # D4 trace criterion vs independent optimum;
        # det default differs (labelled guess)
        e = env("x=[0 10;0 0]; p=zeros(2,2,2);"
                "p(:,:,1)=diag([100 2]);"
                "p(:,:,2)=diag([3 50]);"
                "[f,fp]=fusecovint(x,p,'trace');"
                " s=diag(fp)'; [g,gp]=fusecovint(x,p);"
                " w=diag(gp)';")
        np.testing.assert_allclose(
            get(e).ravel(), [5.25002589, 4.30889657],
            atol=1e-6)
        np.testing.assert_allclose(
            get(e, "w").ravel(), [5.76692038, 3.88466154],
            atol=1e-6)
        # D5 joint GLS, three tracks, cross 2-3
        e = env("x=[0 2 5;0 1 0]; p=zeros(2,2,3);"
                "p(:,:,1)=eye(2); p(:,:,2)=eye(2);"
                "p(:,:,3)=eye(2); c=zeros(2,2,3,3);"
                "c(:,:,2,3)=0.9*eye(2);"
                "c(:,:,3,2)=0.9*eye(2);"
                "[f,fp]=fusexcov(x,p,c); s=f;")
        np.testing.assert_allclose(
            get(e).ravel(), [1.79487179, 0.25641026],
            atol=1e-8)
        # D6 documented history-logic sequence
        e = env("o=trackHistoryLogic("
                "'ConfirmationThreshold',[2 3],"
                "'DeletionThreshold',[4 5]); init(o);"
                " a=checkConfirmation(o);"
                " b=checkDeletion(o); hit(o);"
                " c=checkConfirmation(o);"
                " d=checkDeletion(o); s=[a b c d];"
                " w=output(o);")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0, 1, 1, 0])
        np.testing.assert_allclose(get(e, "w").ravel(),
                                   [1, 1, 0, 0, 0])
        # D6 score init: two documented numbers
        e = env("o=trackScoreLogic();"
                " init(o,1.3,0.1,0.9,1e-6); s=o.Score;"
                " o2=trackScoreLogic("
                "'ConfirmationThreshold',8);"
                " init(o2,1.3,0.1,0.8,1e-3); w=o2.Score;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [11.6699], atol=1e-4)
        np.testing.assert_allclose(get(e, "w").ravel(),
                                   [4.6444], atol=1e-4)
        # D7 verified defaults
        e = env("g=trackGOSPAMetric();"
                " s=[g.Order g.Alpha];"
                " f=trackFuser(); w=f.StateFusion;"
                " sc=trackingScenario();"
                " t=[sc.UpdateRate numel(sc.Platforms)];")
        np.testing.assert_allclose(get(e).ravel(), [2, 2])
        self.assertEqual(e["w"], "Cross")
        np.testing.assert_allclose(get(e, "t").ravel(),
                                   [10, 0])
        # D8 platform mutation, advance, pose, lookup
        e = env("scene=trackingScenario('UpdateRate',10,"
                "'StopTime',0.25);"
                " plat=platform(scene,'Trajectory',"
                "kinematicTrajectory('Position',[0 0 0],"
                "'Velocity',[10 0 0]));"
                " a1=advance(scene); t1=scene.SimulationTime;"
                " a2=advance(scene); t2=scene.SimulationTime;"
                " p=pose(scene.Platforms{1});"
                " s=[numel(scene.Platforms) a1 t1 a2 t2 "
                "p.Position(1)];"
                " [pos,o2,vel,a3,w3]=lookupPose("
                "geoTrajectory([0 0 0;10 0 100],[0 10]),"
                "[5]); w=pos;")
        np.testing.assert_allclose(
            get(e).ravel(), [1, 1, 0, 1, 0.1, 1.0])
        np.testing.assert_allclose(get(e, "w").ravel(),
                                   [5, 0, 50])
        # validation errors
        for src in (
                "s=fusecovint([0 1],ones(1,1,2),'bogus');",
                "x=[0 1]; p=zeros(1,1,2); p(:,:,1)=1;"
                "p(:,:,2)=1; [f,fp]=fusexcov(x,p,2); s=f;",
                "o=trackHistoryLogic(); s=hit(o,1);",
                "o=trackGOSPAMetric('Bogus',1); s=1;",
                "scene=trackingScenario('InitialAdvance',"
                "'Bogus'); s=1;",
                "s=checkConfirmation(1);",
                "tp=theaterPlot(); s=plotTrack(tp,[1 2]);"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (709, 1709, 2709):
            rng = random.Random(seed)
            for _case in range(120):
                m, n = 3, 4
                cost = np.array(
                    [[rng.choice([0, 1, 2, 3, np.inf])
                      for _ in range(n)]
                     for _ in range(m)], dtype=float)
                rc = rng.choice([0, 1, 2, 5])
                cc = rng.choice([0, 1, 2, 5])
                sols = brute_assign(
                    cost, np.full(m, rc), np.full(n, cc))
                optimum = min(s[0] for s in sols)
                lex = min(s[1] for s in sols
                          if s[0] == optimum)
                sd = np.array(
                    [[[rng.uniform(-10, 20)
                       for _ in range(3)]
                      for _ in range(3)]
                     for _ in range(3)])
                sd[0, 0, 0] = 0.0
                sd_best = brute_sd_total(sd)
                # joint-GLS fixture: Sigma = A A' + 0.5 I
                amat = np.array(
                    [[rng.uniform(-1, 1) for _ in range(6)]
                     for _ in range(6)])
                sigma = amat @ amat.T + 0.5 * np.eye(6)
                x = np.array(
                    [[rng.uniform(-5, 5) for _ in range(3)],
                     [rng.uniform(-5, 5) for _ in range(3)]])
                covs = [sigma[2 * i:2 * i + 2,
                              2 * i:2 * i + 2]
                        for i in range(3)]
                cross = np.zeros((2, 2, 3, 3))
                for i in range(3):
                    for j in range(3):
                        cross[:, :, i, j] = sigma[
                            2 * i:2 * i + 2,
                            2 * j:2 * j + 2]
                h_mat = np.vstack([np.eye(2)] * 3)
                prec = h_mat.T @ np.linalg.solve(
                    sigma, h_mat)
                gls_cov = np.linalg.inv(prec)
                gls_state = gls_cov @ h_mat.T \
                    @ np.linalg.solve(sigma, x.T.ravel())
                ci_covs = covs[:2]
                ci_trace = grid_ci(ci_covs, "trace")
                seq = [rng.random() < 0.6
                       for _ in range(8)]
                hist = [0] * 6
                for hit_flag in seq:
                    hist = [1 if hit_flag else 0] + hist[:5]
                src = (
                    f"[a,u,v]=assignmunkres({lit(cost)},"
                    f"[{rc!r} {cc!r}]); "
                    f"[a3,u3,v3]=assignauction({lit(cost)},"
                    f"[{rc!r} {cc!r}]); "
                    "cm=zeros(3,3,3); "
                    + "".join(
                        f"cm(:,:,{k + 1})={lit(sd[:, :, k])}; "
                        for k in range(3))
                    + "[asd,csd,gsd]=assignsd(cm); "
                    f"x={lit(x)}; p=zeros(2,2,3); "
                    + "".join(
                        f"p(:,:,{i + 1})={lit(covs[i])}; "
                        for i in range(3))
                    + "c=zeros(2,2,3,3); "
                    + "".join(
                        f"c(:,:,{i + 1},{j + 1})="
                        f"{lit(cross[:, :, i, j])}; "
                        for i in range(3) for j in range(3)
                        if i != j)
                    + "[fx,fxp]=fusexcov(x,p,c); "
                    "p2=zeros(2,2,2); "
                    f"p2(:,:,1)={lit(ci_covs[0])}; "
                    f"p2(:,:,2)={lit(ci_covs[1])}; "
                    "[fi,fip]=fusecovint(x(:,1:2),p2,"
                    "'trace'); "
                    "o=trackHistoryLogic(); "
                    + "".join("hit(o); " if f else "miss(o); "
                              for f in seq)
                    + "s=[csd fx' fip(1,:) fip(2,:) "
                    "o.History]; w=a; q=a3;")
                e = env(src)
                pairs = [(int(r) - 1, int(c) - 1)
                         for r, c in get(e, "w").reshape(-1, 2)] \
                    if get(e, "w").size else []
                decisions = tuple(
                    next((c for r, c in pairs if r == i), n)
                    for i in range(m))
                apairs = [(int(r) - 1, int(c) - 1)
                          for r, c in
                          get(e, "q").reshape(-1, 2)] \
                    if get(e, "q").size else []
                atot = sum(cost[i, j] for i, j in apairs)
                atot += sum(rc for i in range(m)
                            if i not in [p[0]
                                         for p in apairs])
                atot += sum(cc for j in range(n)
                            if j not in [p[1]
                                         for p in apairs])
                want = np.concatenate([
                    [sd_best], gls_state,
                    ci_trace.ravel(), hist])
                got = get(e).ravel()
                cases += 1
                elements += want.size + m + 1
                if decisions != lex \
                        or not math.isclose(
                            atot, optimum, abs_tol=1e-9) \
                        or got.size != want.size \
                        or not np.allclose(
                            got, want, rtol=1e-6, atol=5e-3):
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, _case,
                              decisions, lex, atot, optimum)
        print(f"fuzz709 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D1-D8 remainder pins ----
    @unittest.expectedFailure
    def test_d1_munkres_tie_order(self):
        # MATLAB tie order unverified; ours is lex-smallest
        e = env("[a,u,v]=assignmunkres([1 1;1 1],10); s=a;")
        np.testing.assert_allclose(get(e), [[1, 2], [2, 1]])

    @unittest.expectedFailure
    def test_d2_lagrangian_gap(self):
        # MATLAB Lagrangian gap may be positive; ours exact
        e = env("cm=ones(8,8,8); [a,c,g]=assignsd(cm); s=g;")
        self.assertGreater(float(get(e).ravel()[0]), 0)

    @unittest.expectedFailure
    def test_d3_empty_assignments_shape(self):
        # documented L-by-2 suggests 0x2; catalogue D3
        # says 0x0 and ours follows the catalogue
        e = env("[a,u,v]=assignmunkres([Inf],10);"
                " s=size(a);")
        np.testing.assert_allclose(get(e).ravel(), [0, 2])

    @unittest.expectedFailure
    def test_d4_fusecovint_trace_default(self):
        # if MATLAB default criterion is trace, not det
        e = env("x=[0 10;0 0]; p=zeros(2,2,2);"
                "p(:,:,1)=diag([100 2]);"
                "p(:,:,2)=diag([3 50]);"
                "[f,fp]=fusecovint(x,p); s=diag(fp)';")
        np.testing.assert_allclose(
            get(e).ravel(), [5.25002589, 4.30889657],
            atol=1e-6)

    @unittest.expectedFailure
    def test_d5_fusexcov_default_factor(self):
        # default crossCovFactor unverified; ours is 0
        e = env("x=[0 2;0 0]; p=zeros(2,2,2);"
                "p(:,:,1)=eye(2); p(:,:,2)=eye(2);"
                "[f,fp]=fusexcov(x,p); s=fp(1,1);"
                "[g,gp]=fusexcov(x,p,0.5); w=gp(1,1);")
        np.testing.assert_allclose(get(e).ravel(),
                                   get(e, "w").ravel())

    @unittest.expectedFailure
    def test_d6_system_object_step_call(self):
        # struct objects: no obj(...) step call
        e = env("o=trackHistoryLogic(); s=o();")
        np.testing.assert_allclose(get(e).ravel(), [0])

    @unittest.expectedFailure
    def test_d7_unverified_defaults(self):
        # CutoffDistance default unverified and absent
        e = env("o=trackOSPAMetric(); s=o.CutoffDistance;")
        np.testing.assert_allclose(get(e).ravel(), [100])

    @unittest.expectedFailure
    def test_d8_sensor_detect_engine(self):
        # no sensor detection model (engine boundary)
        e = env("scene=trackingScenario();"
                " plat=platform(scene,'Sensors',"
                "{fusionRadarSensor(1)});"
                " d=detect(scene); s=numel(d);")
        self.assertGreater(float(get(e).ravel()[0]), 0)


if __name__ == "__main__":
    unittest.main()
