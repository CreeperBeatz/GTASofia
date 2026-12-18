"""c46_10 - the old industrial strip: workshops, warehouses, the "Паплог" siding.

Landuse here is industrial: low sheds and warehouses on dirt yards, two offices, a
half-built frame, a line of houses on the north edge, and - invisible on the map -
the narrow-gauge siding "Паплог" that runs along the east side behind Боян Магесник.
What this file adds: the siding itself (ballast, sleepers, two rails - broken where
the volunteer trees have grown through), gravel work tracks from the warehouse walls
to the service roads, drum and pallet clusters by the sheds, street lights along
Боян Магесник, and a van or two parked off the road where there is room.

Everything is derived from the map data; nothing goes into a traffic lane or inside
a building.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces, rng
from ks import roads as R

X0, Y0, X1, Y1 = 7400.0, 400.0, 7600.0, 600.0
BOX = sbox(X0, Y0, X1, Y1)
BOX2 = sbox(X0 - 1.8, Y0 - 1.8, X1 + 1.8, Y1 + 1.8)
RAIL_ID = "w20104156"          # the siding "Паплог"
ROAD_ID = "w306128019"         # бул... "Боян Магесник" service road
DRUM = ["#7a4a33", "#4a5a66", "#5f6266", "#6b5a3a"]
WOOD = "#8a6f52"
SOFT = ("yard", "grass", "bare", "industrial", "path_unpaved", "parking")
IN_RAIL = sbox(X0 + 1.6, Y0 + 1.6, X1 - 1.6, Y1 - 1.6)   # sleeper ends stay off the border
IN_PROP = sbox(X0 + 1.2, Y0 + 1.2, X1 - 1.2, Y1 - 1.2)   # drums, pallets
IN_CAR = sbox(X0 + 3.2, Y0 + 3.2, X1 - 3.2, Y1 - 3.2)    # vehicles incl. their corners


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "carriageway", "building", "parking",
              "yard", "grass", "path_unpaved", "bare", "industrial", "wood"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved", "cycleway", "steps"): return ground(x, y) + 0.13
    if c in ("yard", "grass", "wood"): return ground(x, y) + 0.06
    return ground(x, y) + 0.02


def _buildings_near(cell):
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    g = unary_union([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(g)
    return g


def _free(hs, pts):
    return all(not hs.contains(Point(p[0], p[1])) for p in pts)


def _road(rid):
    for r in D.roads:
        if r["id"] == rid:
            return r
    return None


def _trees(cell):
    return [p for p in D.points.get("tree", []) if X0 - 15 <= p["x"] <= X1 + 15 and Y0 - 15 <= p["y"] <= Y1 + 15]


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    trees = _trees(cell)
    tpts = [(p["x"], p["y"]) for p in trees]
    soft = unary_union([sf[k] for k in ("yard", "grass", "bare", "industrial", "path_unpaved", "parking")
                        if sf.get(k) is not None and not sf[k].is_empty])
    # 1. the siding "Паплог": ballast, sleepers, rails broken where trees grow through
    r = _road(RAIL_ID)
    if r is not None and len(r["pts"]) > 1:
        line = LineString([p[:2] for p in r["pts"]]).intersection(IN_RAIL)
        if not line.is_empty and line.length > 5:
            m.drape("ballast", line.buffer(1.8, cap_style=2).intersection(BOX2), dz=0.07, step=2)
            def near_tree(p): return any(math.hypot(p[0] - tx, p[1] - ty) < 1.6 for tx, ty in tpts)
            n = int(line.length / 1.2)
            prev = None
            runs = []
            cur = []
            for i in range(n + 1):
                s = line.length * i / n
                p = np.array(line.interpolate(s).coords[0], float)
                t = np.array(line.interpolate(min(s + .3, line.length)).coords[0], float) - \
                    np.array(line.interpolate(max(s - .3, 0.0)).coords[0], float)
                tn = float(np.linalg.norm(t)) or 1.0
                t /= tn
                nrm = np.array([-t[1], t[0]])
                if near_tree(p):
                    if len(cur) > 1: runs.append(cur)
                    cur = []
                    continue
                cur.append((p, nrm))
                # sleeper on the ballast, every 1.2 m
                if prev is None or s - prev > 1.15:
                    z = ground(p[0], p[1])
                    rot = math.degrees(math.atan2(t[1], t[0])) + 90
                    m.box("wood", (p[0], p[1], z + .13), (2.3, .24, .14), rot=rot, color="#6e5a42")
                prev = s
            if len(cur) > 1: runs.append(cur)
            for run in runs:
                for side in (-0.72, 0.72):
                    pts3 = [(p[0] + nrm[0] * side, p[1] + nrm[1] * side, ground(p[0], p[1]) + .24) for p, nrm in run]
                    if len(pts3) > 1:
                        m.tube("rail", pts3, .05, 5)
    # 2. gravel work tracks: warehouse walls that meet the service roads
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("industrial", "warehouse", "office", "commercial", "construction", "yes", "shed"): continue
        ring = b["ring"]; n = len(ring)
        poly = Polygon(ring)
        for e in b["edges"]:
            rd = e.get("road_dist") or 99
            if not (1.5 < rd < 13) or e["len"] < 10 or e["party"] > .5: continue
            p0 = np.array(ring[e["i"]][:2], float); p1 = np.array(ring[(e["i"] + 1) % n][:2], float)
            L = e["len"]; u = (p1 - p0) / L; nr = np.array(e.get("normal"), float)
            mid = (p0 + p1) / 2
            if poly.contains(Point(*(mid + nr * 0.3))): nr = -nr
            pts = []
            for t in np.arange(0.5, L - 0.5 + 0.01, 1.0):
                base = p0 + u * t
                hit = None
                for s in np.arange(0.4, min(rd + 0.5, 10.0) + 0.01, 0.35):
                    pt = base + nr * s
                    if not BOX2.contains(Point(pt)): hit = s - 0.35; break
                    p = Point(pt)
                    if (sf.get("carriageway") is not None and sf["carriageway"].contains(p)) or \
                       (sf.get("pavement") is not None and sf["pavement"].contains(p)):
                        hit = s - 0.35; break
                if hit is not None and hit > 1.2: pts.append((base, base + nr * hit))
            if len(pts) < 4: continue
            band = unary_union([LineString([a, b2]).buffer(2.0, cap_style=2) for a, b2 in pts]).intersection(BOX2)
            band = band.intersection(soft) if not soft.is_empty else band
            if band.is_empty or band.area < 12: continue
            m.drape("gravel", band, dz=0.06, step=2, color="#a59e91")
    # 3. drums and pallets by the warehouse walls
    rr = rng("c46_10", "drums")
    clusters = 0
    for b in D.in_cell("buildings", cell):
        if clusters >= 3: break
        if b["kind"] not in ("industrial", "warehouse", "shed", "yes"): continue
        be = max((e for e in b["edges"] if e["len"] >= 8 and e["party"] < .5),
                 key=lambda e: e.get("len") or 0, default=None)
        if be is None: continue
        ring = b["ring"]; q0 = np.array(ring[be["i"]][:2], float)
        q1 = np.array(ring[(be["i"] + 1) % len(ring)][:2], float)
        vu = (q1 - q0) / be["len"]; vn = np.array([vu[1], -vu[0]])
        poly = Polygon(ring)
        if poly.contains(Point(*((q0 + q1) / 2 + vn * 0.3))): vn = -vn
        base = (q0 + q1) / 2 + vn * 1.3 + vu * rr.uniform(-be["len"] / 4, be["len"] / 4)
        spots = [base + vu * d for d in (0, 0.9, -0.8)]
        if not all(IN_PROP.contains(Point(p)) and _free(hs, [p]) and not R.in_lane(p[0], p[1]) for p in spots): continue
        if not all(_cls(sf, p[0], p[1]) in SOFT for p in spots): continue
        clusters += 1
        for i, p in enumerate(spots[:2]):
            z = ground(p[0], p[1]) + 0.02
            col = rr.choice(DRUM)
            m.revolve("metal", [(0.001, 0), (.29, 0), (.3, .12), (.3, .78), (.29, .9), (.001, .9)],
                      (p[0], p[1], z), 9, color=col)
        p = spots[2]
        z = ground(p[0], p[1]) + 0.02
        rot = rr.uniform(0, 180)
        for k in range(2):
            m.box("wood", (p[0], p[1], z + .07 + k * .15), (1.2, .8, .13), rot=rot, color="#9a7b52")


def place(cell):
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    trees = _trees(cell)
    tpts = [(p["x"], p["y"]) for p in trees]
    # street lights along Боян Магесник, west side (generic lamps cover other streets)
    r = _road(ROAD_ID)
    if r is not None and len(r["pts"]) > 1:
        line = LineString([p[:2] for p in r["pts"]]).intersection(BOX2)
        if not line.is_empty:
            rr = rng("c46_10", "lamps")
            for y in (420, 468, 516, 564):
                s = line.project(Point(X1 - 5, y))
                p = np.array(line.interpolate(s).coords[0], float)
                if not (Y0 - 1 <= p[1] <= Y1 + 1): continue
                t = np.array(line.interpolate(min(s + .5, line.length)).coords[0], float) - \
                    np.array(line.interpolate(max(s - .5, 0.0)).coords[0], float)
                tn = float(np.linalg.norm(t)) or 1.0
                t /= tn
                nrm = np.array([-t[1], t[0]])
                if p[0] + nrm[0] * 2.7 > p[0]: nrm = -nrm          # keep to the west side
                q = p + nrm * 2.7
                if not BOX2.contains(Point(q)) or R.in_lane(q[0], q[1]): continue
                if hs.contains(Point(q)) or any(math.hypot(q[0] - tx, q[1] - ty) < 1.2 for tx, ty in tpts): continue
                if _cls(sf, q[0], q[1]) == "carriageway": continue
                yield "lights/lamp_conc", q[0], q[1], ground(q[0], q[1]) + 0.05, \
                    math.degrees(math.atan2(-nrm[1], -nrm[0])), 1.0
    # a van by the construction site (east strip, clear of its footprint), a wagon
    # by the warehouse, a minivan in the shed yard - all off the road
    for (x, y, name, rot) in ((7432.0, 440.0, "vehicles/ducato", 20),
                              (7521.0, 430.5, "vehicles/wagon", 250),
                              (7431.0, 403.5, "vehicles/minivan", 80)):
        if not IN_CAR.contains(Point(x, y)) or hs.contains(Point(x, y)) or R.in_lane(x, y): continue
        if any(math.hypot(x - tx, y - ty) < 1.8 for tx, ty in tpts): continue
        if _cls(sf, x, y) not in SOFT: continue
        yield name, x, y, ground(x, y) + 0.02, rot, 1.0
    # container and bags as the site's material store (mapped waste points get the generic bins)
    for (x, y, name) in ((7429.5, 442.8, "furniture/container_green"), (7428.3, 442.0, "furniture/trashbag")):
        if not BOX2.contains(Point(x, y)) or hs.contains(Point(x, y)) or R.in_lane(x, y): continue
        if _cls(sf, x, y) not in SOFT: continue
        yield name, x, y, ground(x, y) + 0.03, 15, 1.0
    # benches under the trees along the service road
    n = 0
    for p in trees[::31]:
        if n >= 3: break
        x, y = p["x"], p["y"]; d = p.get("road_dir") or 0
        x += 1.8 * math.cos(math.radians(d + 90)); y += 1.8 * math.sin(math.radians(d + 90))
        if R.in_lane(x, y) or hs.contains(Point(x, y)) or _cls(sf, x, y) not in ("yard", "grass", "bare", "pavement"): continue
        po = R.push_out(x, y)
        if po is None: continue
        yield "furniture/bench_iron", po[0], po[1], _z(sf, po[0], po[1]), d + 90, 1.0
        n += 1