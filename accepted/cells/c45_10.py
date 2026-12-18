"""c45_10 - the strip between бул. "Камчия" and the second row of panels.

Two kindergartens share a big walled yard, a private playground sits behind block 3,
the dog park keeps to the corner by the garages. The generic ground lays lawns and
pavements and the barriers module fences what is mapped; what is missing here: worn
paths from the three staircase entrances to the pavement, the pale-green metal fence
of the kindergarten along its street sides (with gate gaps), flower beds at the
entrances, a clothes line behind the north block, and the playground sets.

Everything is derived from the map data; nothing goes into a traffic lane or inside
a building, and the fence keeps inside the cell (the west corner belongs to c45_9).
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from ks import D, ground, surfaces, rng
from ks import roads as R

X0, Y0, X1, Y1 = 7200.0, 400.0, 7400.0, 600.0
BOX = sbox(X0, Y0, X1, Y1)
BOX2 = sbox(X0 - 1.8, Y0 - 1.8, X1 + 1.8, Y1 + 1.8)
PATH_W = 1.3
FENCE_H = 1.15          # kindergarten railing
GATE_W = 2.6
POST_GAP = 2.8
FENCE_COL = "#7d9187"   # pale green painted metal
CLOTH = ["#98a1a6", "#a59a86", "#8b7d72", "#7e8388", "#9b968a"]
WOOD, WIRE = "#8a6f52", "#5f6266"
SOFT = ("yard", "grass", "bare", "wood", "flowerbed", "path_unpaved")


def _cls(sf, x, y):
    for k in ("pavement", "path_paved", "carriageway", "building", "playground",
              "parking", "pitch", "yard", "grass", "path_unpaved", "flowerbed",
              "bare", "wood", "industrial"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved", "cycleway", "steps"): return ground(x, y) + 0.13
    if c in ("yard", "grass", "wood", "playground", "flowerbed", "path_unpaved"): return ground(x, y) + 0.06
    return ground(x, y) + 0.02


def _buildings_near(cell):
    near = sbox(X0 - 30, Y0 - 30, X1 + 30, Y1 + 30)
    g = unary_union([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)])
    shapely.prepare(g)
    return g


def _free(hs, pts):
    return all(not hs.contains(Point(p[0], p[1])) for p in pts)


def _doors(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]; n = len(ring)
        poly = Polygon(ring)
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= n: continue
            p0 = np.array(ring[i][:2], float); p1 = np.array(ring[(i + 1) % n][:2], float)
            L = float(np.linalg.norm(p1 - p0))
            if L < 1.2: continue
            u = (p1 - p0) / L
            d = min(max(float(e.get("at") or 0.0), 0.4), L - 0.4)
            pd = p0 + u * d
            nr = np.array([u[1], -u[0]])
            if poly.contains(Point(*(pd + nr * 0.3))): nr = -nr
            out.append(dict(b=b, pd=pd, u=u, nr=nr, L=L))
    return out


def _walk(sf, pd, nr, stop_max=18.0):
    pav, car = sf.get("pavement"), sf.get("carriageway")
    for s in np.arange(0.3, stop_max + 0.01, 0.25):
        pt = pd + nr * s
        if not BOX2.contains(Point(pt)): return float(s - 0.25)
        p = Point(pt)
        if (pav is not None and pav.contains(p)) or (car is not None and car.contains(p)):
            return float(s - 0.3)
    return None


def _plan(cell):
    sf = surfaces(cell)
    out = []
    for d in _doors(cell):
        r = rng(d["b"]["id"], "walk%d" % len(out))
        stop = _walk(sf, d["pd"], d["nr"])
        if stop is None or stop < 1.2: continue
        bed = None
        c = d["pd"] + d["nr"] * min(stop - 0.6, 3.0) + d["u"] * (1.9 if r.random() < .5 else -1.9)
        if all(_cls(sf, c[0] + dx, c[1] + dy) in SOFT for dx, dy in ((1.1, .5), (-1.1, .5), (1.1, -.5), (-1.1, -.5))):
            bed = (c[0], c[1], math.degrees(math.atan2(d["u"][1], d["u"][0])))
        out.append(dict(d=d, stop=stop, bed=bed))
    return out


def _area(cell, kind):
    for a in D.in_cell("areas", cell):
        if kind in str(a.get("kind") or "") + str(a.get("tags") or {}):
            return Polygon(a["ring"])
    return None


def _fence_line(m, hs, line):
    """Railing along a LineString already known to be off the lanes: posts + two rails."""
    for part in getattr(line, "geoms", [line]):
        if part.geom_type != "LineString" or part.length < 0.8: continue
        coords = list(part.coords)
        a = np.array(coords[0], float); b = np.array(coords[-1], float)
        if not (BOX2.contains(Point(a)) and BOX2.contains(Point(b))): continue
        if not _free(hs, [a, b, (a + b) / 2]): continue
        L = float(np.linalg.norm(b - a)); u = (b - a) / L
        n = max(1, int(math.ceil(L / POST_GAP)))
        for i in range(n + 1):
            q = a + u * (L * i / n)
            z0 = ground(q[0], q[1]) - .05
            m.tube("metal", [(q[0], q[1], z0), (q[0], q[1], z0 + FENCE_H)], .04, 4, color=FENCE_COL)
        za, zb = ground(a[0], a[1]), ground(b[0], b[1])
        for h in (.5, .95):
            m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .025, 4, color=FENCE_COL)


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    plan = _plan(cell)
    # 1. worn paths + slabs at the doors
    for f in plan:
        d = f["d"]; u, nr, pd = d["u"], d["nr"], d["pd"]
        path = LineString([pd + nr * .15, pd + nr * f["stop"]]).buffer(PATH_W / 2, cap_style=2).intersection(BOX2)
        m.drape("paving", path, dz=0.07, step=2, color="#b3aea3")
        c = pd + nr * .8
        slab = Polygon([c + u * a + nr * v for a, v in ((-.9, -.55), (.9, -.55), (.9, .55), (-.9, .55))])
        m.drape("paving_slab", slab, dz=0.08, step=2, color="#c4c0b5")
    # 2. kindergarten fence: set back inside the mapped area (the roads run right on
    # its boundary), trimmed where a lane still crosses, west corner belongs to c45_9
    kg = _area(cell, "kindergarten")
    if kg is not None and not kg.is_empty:
        kgi = kg.buffer(-3.5, join_style=2)
        ring = list(kgi.exterior.coords)[:-1]
        n = len(ring)
        for i in range(n):
            a = np.array(ring[i], float); b = np.array(ring[(i + 1) % n], float)
            mid = (a + b) / 2
            if mid[0] < X0 + 1.5: continue                    # west corner, cell c45_9 fences it
            outward = np.array([b[1] - a[1], -(b[0] - a[0])])
            outward = outward / (np.linalg.norm(outward) or 1)
            if kgi.contains(Point(*(mid - outward * 0.5))): outward = -outward
            q = mid + outward * 1.5
            if not BOX2.contains(Point(q)): continue
            # fence only when a street is on the other side (within 25 m)
            near_road = False
            for r in D.roads:
                if (r.get("kind") in ("residential", "service", "unclassified", "living_street")) and \
                   LineString([p[:2] for p in r["pts"]]).distance(Point(q)) < 25: near_road = True; break
            if not near_road: continue
            # gate gap at a fraction along the edge, then drop whatever is in a lane
            t = 0.5 if outward[1] < 0 else 0.35               # main gate on the south side
            L = float(np.linalg.norm(b - a)); u = (b - a) / L
            for s0, s1 in ((0.0, max(0.0, t * L - GATE_W / 2)), (min(L, t * L + GATE_W / 2), L)):
                if s1 - s0 < 0.8: continue
                seg = LineString([a + u * s0, a + u * s1]).intersection(BOX2)
                if seg.is_empty: continue
                for sub in getattr(seg, "geoms", [seg]):
                    if sub.geom_type != "LineString" or sub.length < 0.3: continue
                    for part in R.clear(list(sub.coords), margin=.6):
                        _fence_line(m, hs, LineString(part))
    # 3. flower beds beside the entrances
    for f in plan:
        if not f["bed"]: continue
        cx, cy, a = f["bed"]
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        def P(al, be): return (cx + al * ca - be * sa, cy + al * sa + be * ca)
        corners = [P(-1.2, -.55), P(1.2, -.55), P(1.2, .55), P(-1.2, .55)]
        if _free(hs, corners):
            m.drape("soil", Polygon(corners), dz=0.08, step=2, color="#8f8563")
    # 4. one clothes line behind the north block (back to the cell edge)
    cands = []
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "residential", "yes"): continue
        be = max((e for e in b["edges"] if e["len"] >= 6 and e["party"] < .5),
                 key=lambda e: e.get("road_dist") or 30, default=None)
        if be is None or (be.get("road_dist") or 0) < 6: continue
        cands.append(((be.get("road_dist") or 0), b, be))
    for _, b, be in sorted(cands, reverse=True)[:1]:
        ring = b["ring"]; q0 = np.array(ring[be["i"]][:2], float)
        q1 = np.array(ring[(be["i"] + 1) % len(ring)][:2], float)
        vu = (q1 - q0) / be["len"]; vn = np.array([vu[1], -vu[0]])
        if Polygon(ring).contains(Point(*((q0 + q1) / 2 + vn * 0.3))): vn = -vn
        cc = (q0 + q1) / 2 + vn * 2.4
        a_pt = cc - vu * 3.2; b_pt = cc + vu * 3.2
        if not (BOX2.contains(Point(a_pt)) and BOX2.contains(Point(b_pt))): continue
        if not _free(hs, [a_pt, cc, b_pt]): continue
        if not all(_cls(sf, p[0], p[1]) in SOFT for p in (a_pt, cc, b_pt)): continue
        rr = rng(b["id"], "cloth")
        for q in (a_pt, b_pt):
            z0 = ground(q[0], q[1]) - .05
            m.tube("wood", [(q[0], q[1], z0), (q[0], q[1], z0 + 2.1)], .05, 4, color=WOOD)
        za, zb = ground(a_pt[0], a_pt[1]) + 1.95, ground(b_pt[0], b_pt[1]) + 1.95
        m.tube("metal_dark", [(a_pt[0], a_pt[1], za), (b_pt[0], b_pt[1], zb)], .012, 4, color=WIRE)
        for t, cl in ((.28, rr.choice(CLOTH)), (.63, rr.choice(CLOTH))):
            w0 = a_pt + (b_pt - a_pt) * t
            zt = za + (zb - za) * t
            m.quad("fabric", (w0[0], w0[1], zt), (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt),
                   (w0[0] + vu[0] * 1.1, w0[1] + vu[1] * 1.1, zt - .65), (w0[0], w0[1], zt - .65), color=cl)


def place(cell):
    sf = surfaces(cell)
    hs = _buildings_near(cell)
    plan = _plan(cell)
    # shrubs in the flower beds
    for f in plan:
        if not f["bed"]: continue
        cx, cy, a = f["bed"]
        rr = rng(f"bed{cx:.0f}{cy:.0f}", "bush")
        for i in range(3):
            x = cx + rr.uniform(-.9, .9); y = cy + rr.uniform(-.4, .4)
            if hs.contains(Point(x, y)): continue
            yield "trees/shrub", x, y, _z(sf, x, y), rr.uniform(0, 360), rr.uniform(.8, 1.3)
    # sets in the private playground behind block 3
    pg = _area(cell, "playground")
    if pg is not None and not pg.is_empty:
        c = pg.centroid
        rr = rng("c45_10", "play")
        spots = []
        for _ in range(200):
            x = rr.uniform(c.x - 12, c.x + 12); y = rr.uniform(c.y - 12, c.y + 12)
            if not pg.contains(Point(x, y)) or hs.contains(Point(x, y)) or R.in_lane(x, y): continue
            if any(math.hypot(x - sx, y - sy) < 4.5 for sx, sy in spots): continue
            spots.append((x, y))
            if len(spots) == 2: break
        for name, (x, y) in zip(("furniture/swing", "furniture/slide"), spots):
            yield name, x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
    # sets in the kindergarten yard, well inside the fence (away from both buildings)
    kg = _area(cell, "kindergarten")
    if kg is not None and not kg.is_empty:
        kgi = kg.buffer(-4.5, join_style=2)
        rr = rng("c45_10", "kinder")
        spots = []
        for _ in range(300):
            x = rr.uniform(X0 + 40, X1 - 10); y = rr.uniform(Y0 + 40, Y1 - 20)
            if not kgi.contains(Point(x, y)) or x < 7246: continue
            if hs.contains(Point(x, y)) or R.in_lane(x, y): continue
            if any(math.hypot(x - sx, y - sy) < 5.0 for sx, sy in spots): continue
            spots.append((x, y))
            if len(spots) == 3: break
        for name, (x, y) in zip(("furniture/swing", "furniture/slide", "furniture/climbing_frame"), spots):
            yield name, x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
    # bench + bin for the dog park keepers, just west of the park fence
    dp = _area(cell, "dog_park")
    if dp is not None and not dp.is_empty:
        x0g, y0g, x1g, y1g = dp.bounds
        yc = (y0g + y1g) / 2
        placed = 0
        for dx in (2.5, 4.0, 5.5):
            for dy in (0, 2.5, -2.5, 5.0, -5.0):
                x, y = x0g - dx, min(max(yc + dy, Y0 + 2), Y1 - 2)
                if not BOX2.contains(Point(x, y)) or hs.contains(Point(x, y)) or R.in_lane(x, y): continue
                if _cls(sf, x, y) not in ("yard", "grass", "bare", "path_unpaved", "pavement"): continue
                if placed == 0:
                    yield "furniture/bench", x, y, _z(sf, x, y), 90, 1.0
                else:
                    yield "furniture/bin_steel", x + 1.2, y + 0.8, _z(sf, x + 1.2, y + 0.8), 0, 1.0
                placed += 1
                break
            if placed >= 2: break
    # benches under the street trees
    trees = [p for p in D.points.get("tree", []) if X0 <= p["x"] <= X1 and Y0 <= p["y"] <= Y1]
    n = 0
    for p in trees[::23]:
        if n >= 5: break
        x, y = p["x"], p["y"]; d = p.get("road_dir") or 0
        x += 1.7 * math.cos(math.radians(d + 90)); y += 1.7 * math.sin(math.radians(d + 90))
        if R.in_lane(x, y) or hs.contains(Point(x, y)) or _cls(sf, x, y) not in ("yard", "grass", "pavement"): continue
        po = R.push_out(x, y)
        if po is None: continue
        yield "furniture/bench_iron", po[0], po[1], _z(sf, po[0], po[1]), d + 90, 1.0
        n += 1
    # a bin at one entrance
    for f in plan[:3]:
        d = f["d"]; r = rng(d["b"]["id"], "bin")
        x, y = d["pd"] + d["u"] * 1.6 + d["nr"] * 1.1
        if R.in_lane(x, y) or not BOX2.contains(Point(x, y)) or hs.contains(Point(x, y)): continue
        yield "furniture/bin_steel", x, y, _z(sf, x, y), r.uniform(0, 360), 1.0
        break