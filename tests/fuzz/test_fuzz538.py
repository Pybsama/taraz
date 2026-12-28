#!/usr/bin/env python3
import os as _os, sys as _sys  # repo-layout bootstrap: core lives two levels up
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
"""Guard for step 538 Navigation Toolbox core (Lane 2).

The mapping and state-space core of the Navigation Toolbox
was absent: binaryOccupancyMap, occupancyMap, getOccupancy,
setOccupancy, checkOccupancy, inflate, occupancyMatrix,
world2grid, grid2world, local2grid, grid2local,
world2local, local2world, stateSpaceSE2, stateSpaceDubins,
stateSpaceReedsShepp, enforceStateBounds and interpolate
(none a builtin at lane start, 4,116 builtins, +18 from
this lane; registration is the automatic ext_*.py glob,
mr.py untouched, and the existing Mapping ``distance`` is
not overridden).  Contracts read from the official
MathWorks pages: occupancyMap(width,height) with default
Resolution 1 cell/m and the (rows,cols,resolution,'grid'),
(p), (p,resolution) and (sourcemap) forms; grid cell
(1,1) is the top-left corner and GridLocationInWorld the
bottom-left; getOccupancy outside the map returns
DefaultValue with validPts as second output and
getOccupancy(map) the full matrix; checkOccupancy is
0 free, 1 occupied, -1 unknown; setOccupancy takes world,
'local' and 'grid' frames; inflate converts a metric
radius with ceil(Resolution*radius) cells; stateSpaceSE2
defaults Name 'SE2', StateBounds
[-100 100; -100 100; -pi pi], NumStateVariables 3,
WeightXY 1, WeightTheta 0.1; stateSpaceDubins Name
'SE2 Dubins' and MinTurningRadius 1; stateSpaceReedsShepp
MinTurningRadius/ForwardCost/ReverseCost 1; interpolate
ratio in [0,1].  Documented anchors asserted verbatim:
the p example (p(11:20,11:20)=0.75, resolution 10,
getOccupancy [1.5 1] = 0.75, checkOccupancy = 1,
getOccupancy [5 5] 'grid' = 0.5, checkOccupancy = -1),
the [5 5] cell center [4.9 4.9] at Resolution 5, and
interpolate halfway between [2 10 -pi] and [0 -2.5 -pi/4]
= [1 3.7500 -1.9635].  Seeded fuzz (three seeds) against
independent references written separately here (cell-index
arithmetic, threshold status, Euclidean disk inflation,
shortest-arc interpolation): all elements tied to the new
names, so mismatches go from the element count (absence)
to 0.  Twelve undocumented candidate names were rejected.
Deviations D1-D8 are catalogued in fuzz538-fa.md; D1-D7
pinned as expectedFailure, D8 honest without a pin.
Step 541 lifted the D2-D7 pins; the D1 pin stays because
stateValidatorOccupancyMap is undocumented (documented
name validatorOccupancyMap was built instead).
"""
import math
import unittest

import numpy as np

import mr

NAMES = ("binaryOccupancyMap occupancyMap getOccupancy "
         "setOccupancy checkOccupancy inflate "
         "occupancyMatrix world2grid grid2world local2grid "
         "grid2local world2local local2world stateSpaceSE2 "
         "stateSpaceDubins stateSpaceReedsShepp "
         "enforceStateBounds interpolate").split()
REJECTED = ("occupancyGrid binaryOccupancyGrid occupancyProb "
            "gridOccupancy stateSpaceSE2Dubins dubinsSpace "
            "reedsSheppSpace purePursuitController "
            "occupancyCheck mapOccupancy worldToGrid "
            "gridToWorld").split()


def env(src):
    return mr.run_source(src).env


def lit(x):
    x = np.atleast_2d(np.asarray(x, dtype=float))
    return "[" + ";".join(
        " ".join(repr(float(v)) for v in row)
        for row in x) + "]"


def ref_ij(rows, res, origin, xy):
    col = np.ceil((xy[:, 0] - origin[0]) * res)
    from_bottom = np.ceil((xy[:, 1] - origin[1]) * res)
    return np.column_stack([rows - from_bottom + 1.0, col])


def ref_centers(rows, res, origin, ij):
    return np.column_stack([
        origin[0] + (ij[:, 1] - 0.5) / res,
        origin[1] + (rows - ij[:, 0] + 0.5) / res])


def ref_status(vals, valid, binary):
    out = np.full(len(vals), -1.0)
    if binary:
        out[valid & (vals == 1.0)] = 1.0
        out[valid & (vals == 0.0)] = 0.0
    else:
        out[valid & (vals > 0.65)] = 1.0
        out[valid & (vals < 0.2)] = 0.0
    return out


def ref_inflate(grid, cells, binary):
    rows, cols = grid.shape
    mask = grid == 1.0 if binary else grid > 0.65
    out = grid.copy()
    for i in range(rows):
        for j in range(cols):
            if not mask[i, j]:
                continue
            v = 1.0 if binary else grid[i, j]
            for di in range(-cells, cells + 1):
                for dj in range(-cells, cells + 1):
                    if di * di + dj * dj > cells * cells:
                        continue
                    ii, jj = i + di, j + dj
                    if 0 <= ii < rows and 0 <= jj < cols:
                        out[ii, jj] = max(out[ii, jj], v)
    return out


class TestNavigation538(unittest.TestCase):
    def test_exist_built_and_rejected(self):
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(NAMES))
        src += "".join(f"b{i}=exist('{n}');"
                       for i, n in enumerate(REJECTED))
        e = env(src)
        self.assertEqual([e[f"a{i}"][0, 0]
                          for i in range(len(NAMES))],
                         [5] * len(NAMES))
        self.assertEqual(
            [e[f"b{i}"][0, 0] for i in range(len(REJECTED))],
            [0] * len(REJECTED))

    def test_documented_anchors_and_defaults(self):
        e = env(
            "p=0.5*ones(20,20);"
            "p(11:20,11:20)=0.75*ones(10,10);"
            "map=occupancyMap(p,10);"
            "a=getOccupancy(map,[1.5 1]);"
            "b=checkOccupancy(map,[1.5 1]);"
            "c=getOccupancy(map,[5 5],'grid');"
            "d=checkOccupancy(map,[5 5],'grid');"
            "m=binaryOccupancyMap(10,10,5);"
            "setOccupancy(m,[5 5],1);"
            "ij=world2grid(m,[5 5]);"
            "xy=grid2world(m,ij);"
            "g=m.GridSize;r=m.Resolution;"
            "xl=m.XWorldLimits;yl=m.YWorldLimits;"
            "ss=stateSpaceSE2();"
            "st=interpolate(ss,[2 10 -pi],"
            "[0 -2.5 -pi/4],0.5);"
            "nm=ss.Name;wxy=ss.WeightXY;"
            "wth=ss.WeightTheta;nv=ss.NumStateVariables;"
            "sb=ss.StateBounds;"
            "du=stateSpaceDubins();"
            "dn=du.Name;dm=du.MinTurningRadius;"
            "rs=stateSpaceReedsShepp();"
            "rm=rs.MinTurningRadius;rf=rs.ForwardCost;"
            "rr=rs.ReverseCost;"
            "om=occupancyMap(10,10);"
            "og=om.GridSize;or_=om.Resolution;"
            "ft=om.FreeThreshold;ot=om.OccupiedThreshold;"
            "dv=om.DefaultValue;"
            "gm=occupancyMap(3,4,2,'grid');"
            "gg=gm.GridSize;"
            "[v,valid]=getOccupancy(map,[1.5 1;100 100]);")
        # official p example, verbatim
        self.assertEqual(e["a"][0, 0], 0.75)
        self.assertEqual(e["b"][0, 0], 1.0)
        self.assertEqual(e["c"][0, 0], 0.5)
        self.assertEqual(e["d"][0, 0], -1.0)
        # official [5 5] cell center [4.9 4.9] at res 5
        self.assertTrue(np.allclose(e["xy"], [[4.9, 4.9]]))
        self.assertTrue(np.allclose(e["g"], [[50, 50]]))
        self.assertEqual(e["r"][0, 0], 5.0)
        self.assertTrue(np.allclose(e["xl"], [[0, 10]]))
        self.assertTrue(np.allclose(e["yl"], [[0, 10]]))
        # official interpolate example, verbatim
        self.assertTrue(np.allclose(
            e["st"], [[1.0, 3.75, -1.9635]], atol=5e-5))
        self.assertEqual(e["nm"], "SE2")
        self.assertEqual(e["wxy"][0, 0], 1.0)
        self.assertEqual(e["wth"][0, 0], 0.1)
        self.assertEqual(e["nv"][0, 0], 3.0)
        self.assertTrue(np.allclose(
            e["sb"], [[-100, 100], [-100, 100],
                      [-math.pi, math.pi]]))
        self.assertEqual(e["dn"], "SE2 Dubins")
        self.assertEqual(e["dm"][0, 0], 1.0)
        self.assertEqual(e["rm"][0, 0], 1.0)
        self.assertEqual(e["rf"][0, 0], 1.0)
        self.assertEqual(e["rr"][0, 0], 1.0)
        self.assertTrue(np.allclose(e["og"], [[10, 10]]))
        self.assertEqual(e["or_"][0, 0], 1.0)
        self.assertEqual(e["ft"][0, 0], 0.2)
        self.assertEqual(e["ot"][0, 0], 0.65)
        self.assertEqual(e["dv"][0, 0], 0.5)
        self.assertTrue(np.allclose(e["gg"], [[3, 4]]))
        self.assertTrue(np.allclose(e["v"], [[0.75], [0.5]]))
        self.assertTrue(np.allclose(e["valid"], [[1], [0]]))

    def test_invalid_inputs_error(self):
        for src in (
                "m=binaryOccupancyMap(-1,10);",
                "m=binaryOccupancyMap(10,10,0);",
                "m=occupancyMap([0 2;0 0]);",
                "m=binaryOccupancyMap([0 0.5;0 1]);",
                "m=occupancyMap(10,10);"
                "v=getOccupancy(m,[1 2],'mars');",
                "m=binaryOccupancyMap(10,10);"
                "setOccupancy(m,[1 1],2);",
                "m=binaryOccupancyMap(10,10);"
                "setOccupancy(m,[1 1;2 2],[1;1;1]);",
                "m=binaryOccupancyMap(10,10);inflate(m,-1);",
                "m=binaryOccupancyMap(10,10);"
                "inflate(m,1.5,'grid');",
                "ss=stateSpaceSE2([0 1;0 1]);",
                "ss=stateSpaceSE2([1 0;0 1;-pi pi]);",
                "ss=stateSpaceSE2();"
                "s=interpolate(ss,[0 0 0],[1 1 0],1.5);",
                "ss=stateSpaceDubins();"
                "s=interpolate(ss,[0 0 0],[1 1 0],1.5);",
                "m=occupancyMap(10,10);"
                "ij=world2grid(m,[1 2 3]);",
                "v=getOccupancy(3,[1 1]);",
        ):
            with self.assertRaises(Exception, msg=src):
                env(src)

    def test_seeded_fuzz(self):
        cases = elements = mismatches = 0

        def count(got, want):
            nonlocal elements, mismatches
            got = np.asarray(got, dtype=float)
            want = np.asarray(want, dtype=float)
            elements += want.size
            mismatches += int(np.sum(
                ~np.isclose(got, want, rtol=1e-9,
                            atol=1e-9)))

        for seed in (538538, 2718, 42):
            rng = np.random.default_rng(seed)

            # --- maps: set/get/check/convert, 120 draws ---
            for i in range(120):
                rows = int(rng.integers(4, 15))
                cols = int(rng.integers(4, 15))
                res = float(rng.choice([0.5, 1.0, 2.0, 5.0]))
                binary = i % 2 == 0
                if binary:
                    grid = (rng.uniform(size=(rows, cols))
                            < 0.3).astype(float)
                    ctor = "binaryOccupancyMap"
                    default = 0.0
                else:
                    grid = np.clip(
                        rng.uniform(size=(rows, cols)),
                        0.001, 0.999)
                    ctor = "occupancyMap"
                    default = 0.5
                npts = 25
                xy = np.column_stack([
                    rng.uniform(-1.0, cols / res + 1.0, npts),
                    rng.uniform(-1.0, rows / res + 1.0, npts)])
                ij_want = ref_ij(rows, res, [0.0, 0.0], xy)
                valid = (ij_want[:, 0] >= 1) \
                    & (ij_want[:, 0] <= rows) \
                    & (ij_want[:, 1] >= 1) \
                    & (ij_want[:, 1] <= cols)
                vals = np.full(npts, default)
                ii = ij_want[valid].astype(int)
                vals[valid] = grid[ii[:, 0] - 1, ii[:, 1] - 1]
                status = ref_status(vals, valid, binary)
                centers = ref_centers(rows, res, [0.0, 0.0],
                                      ij_want)
                e = env(
                    f"G={lit(grid)};"
                    f"m={ctor}(G,{res!r});"
                    f"xy={lit(xy)};"
                    "[v,valid]=getOccupancy(m,xy);"
                    "st=checkOccupancy(m,xy);"
                    "ij=world2grid(m,xy);"
                    "cen=grid2world(m,ij);"
                    "mat=occupancyMatrix(m);"
                    "full=getOccupancy(m);"
                    "chk=checkOccupancy(m);"
                    "gs=m.GridSize;")
                cases += 1
                count(e["v"].ravel(), vals)
                count(e["valid"].ravel(), valid.astype(float))
                count(e["st"].ravel(), status)
                count(e["ij"], ij_want)
                count(e["cen"], centers)
                count(e["mat"], grid)
                count(e["full"], grid)
                count(e["chk"], ref_status(
                    grid.ravel(),
                    np.ones(grid.size, bool),
                    binary).reshape(grid.shape))
                count(e["gs"], [[rows, cols]])

            # --- set + inflate + local frame, 80 draws ---
            for i in range(80):
                rows = int(rng.integers(5, 13))
                cols = int(rng.integers(5, 13))
                res = float(rng.choice([1.0, 2.0, 4.0]))
                binary = i % 2 == 0
                grid = np.zeros((rows, cols)) if binary \
                    else np.full((rows, cols), 0.5)
                nset = 12
                ij_set = np.column_stack([
                    rng.integers(1, rows + 1, nset),
                    rng.integers(1, cols + 1, nset)]
                ).astype(float)
                if binary:
                    set_vals = np.ones(nset)
                else:
                    set_vals = rng.uniform(0.7, 0.99, nset)
                for (ii, jj), v in zip(ij_set, set_vals):
                    grid[int(ii) - 1, int(jj) - 1] = v
                radius = float(rng.choice(
                    [0.0, 0.3, 0.5, 1.0, 1.2]))
                cells = int(math.ceil(res * radius - 1e-9))
                inflated = ref_inflate(grid, cells, binary) \
                    if cells else grid
                ctor = "binaryOccupancyMap" if binary \
                    else "occupancyMap"
                e = env(
                    f"m={ctor}({rows},{cols},{res!r},'grid');"
                    f"ij={lit(ij_set)};"
                    f"vals={lit(set_vals.reshape(-1, 1))};"
                    "setOccupancy(m,ij,vals,'grid');"
                    f"inflate(m,{radius!r});"
                    "mat=occupancyMatrix(m);"
                    "loc=grid2local(m,ij);"
                    "back=local2grid(m,loc);"
                    "w=local2world(m,loc);"
                    "l=world2local(m,w);")
                cases += 1
                count(e["mat"], inflated)
                count(e["loc"], ref_centers(
                    rows, res, [0.0, 0.0], ij_set))
                count(e["back"], ij_set)
                count(e["w"], e["loc"])
                count(e["l"], e["loc"])

            # --- state spaces, 60 draws ---
            for i in range(60):
                bounds = np.array([
                    [-rng.uniform(1, 50), rng.uniform(1, 50)],
                    [-rng.uniform(1, 50), rng.uniform(1, 50)],
                    [-math.pi, math.pi]])
                s1 = np.array([rng.uniform(-80, 80),
                               rng.uniform(-80, 80),
                               rng.uniform(-4 * math.pi,
                                           4 * math.pi)])
                s2 = np.array([rng.uniform(-80, 80),
                               rng.uniform(-80, 80),
                               rng.uniform(-math.pi, math.pi)])
                ratios = np.sort(rng.uniform(0.0, 1.0, 9))
                dtheta = (s2[2] - s1[2] + math.pi) \
                    % (2 * math.pi) - math.pi
                interp = np.column_stack([
                    s1[0] + ratios * (s2[0] - s1[0]),
                    s1[1] + ratios * (s2[1] - s1[1]),
                    (s1[2] + ratios * dtheta + math.pi)
                    % (2 * math.pi) - math.pi])
                clamped = np.minimum(
                    np.maximum(
                        np.array([s1[0], s1[1],
                                  (s1[2] + math.pi)
                                  % (2 * math.pi) - math.pi]),
                        bounds[:, 0]),
                    bounds[:, 1])
                e = env(
                    f"ss=stateSpaceSE2({lit(bounds)});"
                    f"s1={lit(s1)};s2={lit(s2)};"
                    f"r={lit(ratios)};"
                    "st=interpolate(ss,s1,s2,r);"
                    "en=enforceStateBounds(ss,s1);"
                    "sb=ss.StateBounds;")
                cases += 1
                count(e["st"], interp)
                count(e["en"], [clamped])
                count(e["sb"], bounds)

            # --- invalid inputs, 40 cases ---
            invalid = []
            for i in range(10):
                invalid.append(
                    f"m=binaryOccupancyMap({-i - 1},10);")
                invalid.append(
                    "m=occupancyMap(10,10);"
                    f"v=getOccupancy(m,[1 1],'frame{i}');")
                invalid.append(
                    "ss=stateSpaceSE2();"
                    "s=interpolate(ss,[0 0 0],[1 1 0],"
                    f"{1.1 + i});")
                invalid.append(
                    "m=binaryOccupancyMap(10,10);"
                    f"inflate(m,{-i - 1});")
            for src in invalid:
                cases += 1
                elements += 1
                try:
                    env(src)
                    mismatches += 1
                except Exception:
                    pass

        print(f"fuzz538 cases={cases} elements={elements} "
              f"mismatches={mismatches}")
        self.assertEqual(cases, 3 * (120 + 80 + 60 + 40))
        self.assertEqual(elements, ELEMENTS)
        self.assertEqual(mismatches, 0)

    @unittest.expectedFailure
    def test_d1_planners_validators_controllers(self):
        names = ("plannerRRT plannerAStarGrid "
                 "stateValidatorOccupancyMap "
                 "validatorOccupancyMap controllerPurePursuit "
                 "controllerVFH mobileRobotPRM rangeSensor "
                 "lidarSensor").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d2_map_variants(self):
        names = ("occupancyMap3D signedDistanceMap mapLayer "
                 "multiLayerMap").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d3_ray_and_update(self):
        names = ("raycast rayIntersection insertRay "
                 "updateOccupancy buildMap move syncWith") \
            .split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d4_path_and_sampling(self):
        names = ("navPath stateSpaceSE3 sampleUniform "
                 "sampleGaussian").split()
        src = "".join(f"a{i}=exist('{n}');"
                      for i, n in enumerate(names))
        e = env(src)
        self.assertEqual(
            [e[f"a{i}"][0, 0] for i in range(len(names))],
            [5] * len(names))

    def test_d5_curve_interpolate(self):
        e = env("ss=stateSpaceDubins();"
                "s=interpolate(ss,[0 0 0],[2 0 pi],0.5);")
        self.assertEqual(e["s"].shape, (1, 3))

    def test_d6_default_ctor_and_resample(self):
        e = env("m=binaryOccupancyMap();g=m.GridSize;"
                "m2=occupancyMap(binaryOccupancyMap(10,10,2),"
                "5);g2=m2.GridSize;")
        self.assertTrue(np.allclose(e["g2"], [[50, 50]]))

    def test_d7_handle_alias_and_class(self):
        e = env("m=binaryOccupancyMap(10,10);m2=m;"
                "setOccupancy(m2,[5 5],1);"
                "v=getOccupancy(m,[5 5]);c=class(m);")
        self.assertEqual(e["v"][0, 0], 1.0)
        self.assertEqual(e["c"], "binaryOccupancyMap")


ELEMENTS = 197883

if __name__ == "__main__":
    unittest.main()
