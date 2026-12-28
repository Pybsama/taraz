#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 706 Sensor Fusion remainder (Lane 2).

"Sensor Fusion" appears twice in PHASES-fa.md (steps
462/465: motion models and filters); the assignment,
covariance-fusion, metrics, track-logic and scenario core
was absent.  Absence of all 24 names verified against
mr.BUILTINS before building (total 5569 at first check,
moving with parallel lanes); this file adds exactly 24.
Contracts from the official MathWorks Sensor Fusion and
Tracking Toolbox function list and reference pages:
assignmunkres/assignjv/assignauction/assignkbest with
costmatrix and costofnonassignment (documented
assignmunkres two-track/three-detection example and the
assignkbest 5x4 Inf example with k=5), assignsd and
assignkbestsd with dummy index 1 and
assignments/cost/solutionGap outputs, fusecovunion with
its documented three-track example, trackHistoryLogic
defaults [2 3]/[6 6], trackScoreLogic defaults 20/-5,
trackAssignmentMetrics thresholds 1/2, trackingScenario
UpdateRate 10, geoTrajectory documented waypoints.
System objects are structs; no step/scenario engine.
Seeded fuzz (three seeds) against independent brute-force
enumeration and grid references.  Undocumented names
rejected and pinned.  Deviations D1-D8 in fuzz706-fa.md,
all pinned expectedFailure.
"""
import itertools
import math
import random
import unittest

import numpy as np

import mr

NAMES = ("assignmunkres assignjv assignauction assignkbest "
         "assignsd assignkbestsd fusecovint fusecovunion "
         "fusexcov staticDetectionFuser trackFuser "
         "fuserSourceConfiguration trackHistoryLogic "
         "trackScoreLogic trackAssignmentMetrics "
         "trackErrorMetrics trackOSPAMetric "
         "trackGOSPAMetric trackingScenario platform "
         "kinematicTrajectory geoTrajectory "
         "fusionRadarSensor theaterPlot").split()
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


# ---- independent references (enumeration / grid) ----
def brute_assign(cost, rcost, ccost):
    """All matchings by row recursion; sorted by total."""
    m, n = cost.shape
    sols = []

    def rec(i, used, pairs, tot):
        if i == m:
            uc = [j for j in range(n) if j not in used]
            sols.append((tot + sum(ccost[j] for j in uc),
                         list(pairs)))
            return
        rec(i + 1, used, pairs, tot + rcost[i])
        for j in range(n):
            if j not in used and math.isfinite(cost[i, j]):
                rec(i + 1, used | {j}, pairs + [(i, j)],
                    tot + cost[i, j])

    rec(0, set(), [], 0.0)
    sols.sort(key=lambda s: s[0])
    return sols


def brute_sd(cost):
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
    sols = []

    def rec(uncovered, chosen, tot):
        if not uncovered:
            sols.append((tot, list(chosen)))
            return
        e = min(uncovered)
        for idx, cover, c in tuples:
            if e in cover and cover <= uncovered:
                rec(uncovered - cover, chosen + [idx],
                    tot + c)

    rec(frozenset(entities), [], 0.0)
    sols.sort(key=lambda s: s[0])
    uniq, seen = [], set()
    for tot, chosen in sols:
        key = tuple(sorted(chosen))
        if key not in seen:
            seen.add(key)
            uniq.append((tot, chosen))
    return uniq


def grid_ci(x, covs):
    best = None
    invs = [np.linalg.inv(c) for c in covs]
    for w in np.linspace(0.0, 1.0, 2001):
        p = np.linalg.inv(w * invs[0] + (1 - w) * invs[1])
        v = np.linalg.slogdet(p)[1]
        if best is None or v < best[0]:
            state = p @ (w * invs[0] @ x[:, 0]
                         + (1 - w) * invs[1] @ x[:, 1])
            best = (v, state, p)
    return best[1], best[2]


def cu_candidate_logdet(x, covs):
    """Independent feasible CU candidate: centroid mean,
    P = sum of Pi + di di' (bounds each term).  The true
    CU optimum must not have larger logdet."""
    mean = x.mean(axis=1)
    p = np.zeros((2, 2))
    for i in range(x.shape[1]):
        d = (x[:, i] - mean).reshape(2, 1)
        p += covs[i] + d @ d.T
    return np.linalg.slogdet(p)[1]


class TestFuzz706(unittest.TestCase):
    def test_names_present(self):
        self.assertEqual(len(NAMES), 24)
        for n in NAMES:
            self.assertIn(n, mr.BUILTINS)

    def test_rejected_absent(self):
        self.assertEqual(len(REJECTED), 27)
        for n in REJECTED:
            self.assertNotIn(n, mr.BUILTINS)

    def test_help_examples_run(self):
        for n in NAMES:
            ex = [l for l in mr.BUILTIN_HELP[n].splitlines()
                  if l.startswith("مثال:")]
            self.assertEqual(len(ex), 1, n)
            e = env(ex[0][len("مثال:"):].strip())
            self.assertIn("s", e, n)

    def test_documented_examples(self):
        # assignmunkres documented example: detection 3
        # unassigned, detections 1/2 to tracks 1/2
        e = env("[a,u,v]=assignmunkres("
                "[0.1414 1.5556 2.0616;"
                "1.2728 0.1414 1.1180],0.2); s=a; w=v;")
        np.testing.assert_allclose(get(e), [[1, 1], [2, 2]])
        np.testing.assert_allclose(get(e, "w").ravel(), [3])
        # assignkbest documented 5x4 Inf example, k=5;
        # costs by independent enumeration
        e = env("[a,u,v,c]=assignkbest("
                "[10 5 8 9;7 Inf 20 Inf;Inf 21 Inf Inf;"
                "Inf 15 17 Inf;Inf Inf 16 22],100,5); s=c;")
        np.testing.assert_allclose(
            get(e).ravel(), [147, 151, 152, 153, 154])
        # fusecovunion documented input: fused covariance
        # bounds every individual mean/covariance (CU)
        e = env("x=[1 2 2;2 2 3;0 0 0]; p=zeros(3,3,3);"
                "p(:,:,1)=[10 5 0;5 10 0;0 0 1];"
                "p(:,:,2)=[10 -5 0;-5 10 0;0 0 1];"
                "p(:,:,3)=[12 9 0;9 12 0;0 0 1];"
                "[f,fp]=fusecovunion(x,p); s=f; w=fp;")
        f, fp = get(e).ravel(), get(e, "w")
        xs = [np.array([1., 2, 0]), np.array([2., 2, 0]),
              np.array([2., 3, 0])]
        ps = [np.array([[10., 5, 0], [5, 10, 0],
                        [0, 0, 1]]),
              np.array([[10., -5, 0], [-5, 10, 0],
                        [0, 0, 1]]),
              np.array([[12., 9, 0], [9, 12, 0],
                        [0, 0, 1]])]
        for xi, pi in zip(xs, ps):
            d = (xi - f).reshape(3, 1)
            self.assertGreaterEqual(
                np.linalg.eigvalsh(fp - pi - d @ d.T).min(),
                -1e-6)
        # constructor documented defaults / examples
        e = env("h=trackHistoryLogic(); "
                "s=[h.ConfirmationThreshold "
                "h.DeletionThreshold]; w=h.History;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [2, 3, 6, 6])
        self.assertEqual(get(e, "w").shape, (1, 6))
        e = env("o=trackScoreLogic(); "
                "s=[o.ConfirmationThreshold "
                "o.DeletionThreshold o.Score o.MaxScore];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [20, -5, 0, 0])
        e = env("o=trackAssignmentMetrics("
                "'AssignmentDistance','posabserr',"
                "'DivergenceDistance','posabserr',"
                "'DivergenceThreshold',1,"
                "'AssignmentThreshold',0.85); "
                "s=[o.AssignmentThreshold "
                "o.DivergenceThreshold];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [0.85, 1.0])
        e = env("o=trackingScenario(); "
                "s=[o.UpdateRate o.StopTime "
                "o.IsEarthCentered];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [10, np.inf, 0])
        e = env("scene=trackingScenario("
                "'IsEarthCentered',true); "
                "plane=platform(scene,'Trajectory',"
                "geoTrajectory([-12.338 -71.349 10600;"
                "42.390 -71.349 0],[0 36000])); s=1;")
        np.testing.assert_allclose(get(e).ravel(), [1])
        e = env("o=trackOSPAMetric('Distance','posabserr',"
                "'CutoffDistance',1,'LabelingError',0.25);"
                " g=trackGOSPAMetric('Distance',"
                "'posabserr','CutoffDistance',1,"
                "'SwitchingPenalty',0.25); "
                "s=[o.CutoffDistance o.LabelingError "
                "g.SwitchingPenalty];")
        np.testing.assert_allclose(get(e).ravel(),
                                   [1, 0.25, 0.25])
        e = env("o=trackFuser(); s=o.AssignmentThreshold;")
        np.testing.assert_allclose(get(e).ravel(),
                                   [30, np.inf])
        # validation errors
        for src in (
                "s=assignmunkres([1 NaN;2 3],10);",
                "s=assignkbest([1 2;3 4],10,0);",
                "s=assignsd(ones(2,2),0.01,100,'bogus');",
                "x=[0 1]; p=zeros(1,1,2); p(:,:,1)=-1;"
                "p(:,:,2)=1; [f,fp]=fusecovint(x,p); s=f;",
                "o=trackHistoryLogic('Bogus',1); s=1;",
                "o=platform(1); s=1;",
                "o=fusionRadarSensor(0); s=1;",
                "o=trackOSPAMetric('Distance','bogus');"
                " s=1;"):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_fuzz_three_seeds(self):
        cases = elements = mismatches = 0
        for seed in (706, 1706, 2706):
            rng = random.Random(seed)
            for _case in range(120):
                m, n = rng.choice([(3, 4), (4, 3), (3, 3),
                                   (4, 4)])
                cost = np.array(
                    [[rng.uniform(-5, 30)
                      if rng.random() > 0.15 else np.inf
                      for _ in range(n)]
                     for _ in range(m)])
                rc = rng.uniform(0, 25)
                cc = rng.uniform(0, 25)
                rcost = np.full(m, rc)
                ccost = np.full(n, cc)
                brute = brute_assign(cost, rcost, ccost)
                # S-D tensor 3x3x3, dummy row/col/page 1
                sd = np.array(
                    [[[rng.uniform(-10, 20)
                       for _ in range(3)]
                      for _ in range(3)]
                     for _ in range(3)])
                sd[0, 0, 0] = 0.0
                brute_sd_sols = brute_sd(sd)
                # covariance fusion, two 2-D tracks
                x = np.array([[rng.uniform(-10, 10),
                               rng.uniform(-10, 10)],
                              [rng.uniform(-10, 10),
                               rng.uniform(-10, 10)]])
                covs = []
                for _i in range(2):
                    a = np.array(
                        [[rng.uniform(-2, 2),
                          rng.uniform(-2, 2)],
                         [rng.uniform(-2, 2),
                          rng.uniform(-2, 2)]])
                    covs.append(a @ a.T
                                + rng.uniform(0.2, 2)
                                * np.eye(2))
                pab = rng.uniform(-0.3, 0.3) * np.eye(2)
                src = (
                    f"[a,u,v]=assignmunkres({lit(cost)},"
                    f"[{rc!r} {cc!r}]); "
                    f"[a2,u2,v2]=assignjv({lit(cost)},"
                    f"[{rc!r} {cc!r}]); "
                    f"[a3,u3,v3]=assignauction({lit(cost)},"
                    f"[{rc!r} {cc!r}]); "
                    f"[ak,uk,vk,ck]=assignkbest({lit(cost)},"
                    f"[{rc!r} {cc!r}],3); "
                    "cm=zeros(3,3,3); "
                    + "".join(
                        f"cm(:,:,{k + 1})={lit(sd[:, :, k])}; "
                        for k in range(3))
                    + "[asd,csd,gsd]=assignsd(cm); "
                    "[akb,ckb,gkb]=assignkbestsd(cm,3); "
                    f"x={lit(x)}; p=zeros(2,2,2); "
                    f"p(:,:,1)={lit(covs[0])}; "
                    f"p(:,:,2)={lit(covs[1])}; "
                    "[fi,fip]=fusecovint(x,p); "
                    + ("[fu,fup]=fusecovunion(x,p); "
                       if _case % 6 == 0 else
                       "fu=x(:,1); fup=p(:,:,1); ")
                    + f"[fx,fxp]=fusexcov(x,p,{lit(pab)}); "
                    "s=[ck' csd ckb' fi' fip(1,:) fip(2,:) "
                    "fx' fxp(1,:) fxp(2,:)]; w=a; "
                    "q=[fu' fup(1,:) fup(2,:)];")
                e = env(src)
                # validity + optimality of munkres pairs
                pairs = [(int(r) - 1, int(c) - 1)
                         for r, c in get(e, "w").reshape(-1, 2)] \
                    if get(e, "w").size else []
                tot = sum(cost[i, j] for i, j in pairs)
                tot += sum(rcost[i] for i in range(m)
                           if i not in [p[0] for p in pairs])
                tot += sum(ccost[j] for j in range(n)
                           if j not in [p[1] for p in pairs])
                ci_state, ci_cov = grid_ci(x, covs)
                s_mat = covs[0] + covs[1] - pab - pab.T
                gain = (covs[0] - pab) @ np.linalg.inv(s_mat)
                fx_state = x[:, 0] + gain @ (x[:, 1]
                                             - x[:, 0])
                fx_cov = covs[0] - gain @ (covs[0] - pab.T)
                want = np.concatenate([
                    [b[0] for b in brute[:3]],
                    [brute_sd_sols[0][0]],
                    [b[0] for b in brute_sd_sols[:3]],
                    ci_state, ci_cov.ravel(),
                    fx_state, fx_cov.ravel()])
                got = get(e).ravel()
                cases += 1
                elements += want.size + 1
                if got.size != want.size or not np.allclose(
                        got, want, rtol=1e-6, atol=1e-2):
                    mismatches += 1
                    if mismatches <= 3:
                        print("mismatch", seed, _case,
                              np.max(np.abs(got - want))
                              if got.size == want.size
                              else (got.size, want.size))
                # CU properties: bounds each track and
                # beats the independent feasible candidate
                if _case % 6 != 0:
                    q = None
                else:
                    q = get(e, "q").ravel()
                if q is None:
                    cu_mean = cu_cov = None
                else:
                    cu_mean = q[:2]
                    cu_cov = q[2:].reshape(2, 2)
                    elements += 3
                for i in range(2 if q is not None else 0):
                    d = (x[:, i] - cu_mean).reshape(2, 1)
                    if np.linalg.eigvalsh(
                            cu_cov - covs[i]
                            - d @ d.T).min() < -1e-6:
                        mismatches += 1
                if q is not None and \
                        np.linalg.slogdet(cu_cov)[1] > \
                        cu_candidate_logdet(x, covs) + 1e-6:
                    mismatches += 1
                if not math.isclose(tot, brute[0][0],
                                    rel_tol=1e-9,
                                    abs_tol=1e-9):
                    mismatches += 1
        print(f"fuzz706 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(mismatches, 0)
        self.assertGreaterEqual(cases, 300)
        self.assertGreaterEqual(elements, 3000)

    # ---- D4/D7 pins remain; D1/D2/D3/D5/D6/D8 pins removed
    # in step 709 (ext_compat709.py) where they now pass ----



    @unittest.expectedFailure
    def test_d4_fusecovint_trace_criterion(self):
        # if MATLAB optimises trace, not logdet, fused
        # covariance differs on this case
        e = env("x=[0 10;0 0]; p=zeros(2,2,2);"
                "p(:,:,1)=diag([100 2]);"
                "p(:,:,2)=diag([3 50]);"
                "[f,fp]=fusecovint(x,p); s=diag(fp)';")
        np.testing.assert_allclose(
            get(e).ravel(), [5.25021198, 4.30871049],
            atol=1e-4)



    @unittest.expectedFailure
    def test_d7_unverified_defaults(self):
        # only verified defaults stored; CutoffDistance
        # default unverified and absent until set
        e = env("o=trackOSPAMetric(); s=o.CutoffDistance;")
        np.testing.assert_allclose(get(e).ravel(), [100])



if __name__ == "__main__":
    unittest.main()
