"""c48_06 - the mixed edge of the Slatina west industrial zone along VLADIMIR BALAN.

One row of old low plants: a 3-storey brick admin block, two 1-storey office halls,
a 5-storey office, a small electronics shop, two old workers' houses and a few
warehouses, with the railway siding behind. The generic ground leaves the plots
empty: what is missing here are the worn gravel paths from the plant doors to the
road, the transformer kiosk, groups of waste containers, cars parked in the yards,
street lamps on the un-mapped service roads, benches and bins at the offices, and
the low wire fence of the two old houses' little gardens.

Everything is derived from the map data; nothing goes into a traffic lane or inside
a building, and everything stays inside the cell box.
"""
import math, functools
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString, box as sbox
from ks import D, ground, surfaces, rng, cell_box, Wall
from ks import roads as R

CELL = "c48_06"
BOX = cell_box(CELL)
HS_CACHE = {}

FENCE_H = 1.15          # low wire fence of the house gardens
FENCE_COL = "#848a86"
POST_GAP = 2.6
GATE_W = 2.2
PATH_W = 1.6            # worn gravel path across the yard
CAR_NAMES = ("logan", "hatch", "punto", "wagon", "compact", "suzuki", "saloon", "minivan", "tucson", "hatch5")


def _hs():
    if "g" not in HS_CACHE:
        g = shapely.union_all([Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(BOX.buffer(30))])
        shapely.prepare(g); HS_CACHE["g"] = g
    return HS_CACHE["g"]


@functools.lru_cache(None)
def _roads():
    out = []
    for r in D.roads:
        if r["kind"] in ("service", "residential", "unclassified", "primary", "secondary", "tertiary", "living_street", "pedestrian"):
            g = LineString([p[:2] for p in r["pts"]])
            if g.intersects(BOX.buffer(50)): out.append((g, float(r.get("width") or 5.0)))
    return out


def _cls(sf, x, y):
    for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved",
              "cycleway", "parking", "pitch", "playground", "yard", "grass", "wood",
              "flowerbed", "path_unpaved", "bare", "industrial"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)): return k
    return None


def _z(sf, x, y):
    c = _cls(sf, x, y)
    if c in ("pavement", "path_paved", "cycleway", "steps"): return ground(x, y) + 0.13
    if c in ("yard", "grass", "wood", "playground", "flowerbed", "path_unpaved"): return ground(x, y) + 0.06
    return ground(x, y) + 0.02


def _free(x, y, sf, ok=("industrial", "bare", "yard", "grass")):
    if not BOX.contains(Point(x, y)): return False
    if R.in_lane(x, y): return False
    if _hs().contains(Point(x, y)): return False
    return _cls(sf, x, y) in ok


def _wall_pts(b):
    """(mid, outward normal, length) of every free wall that faces a road within 30 m."""
    ring = b["ring"]; poly = Polygon(ring); out = []
    for e in b["edges"]:
        if e["party"] >= .5 or e["len"] < 3: continue
        rd = e.get("road_dist")
        if rd is None or rd > 30: continue
        i = e["i"]; p0 = np.array(ring[i][:2], float); p1 = np.array(ring[(i + 1) % len(ring)][:2], float)
        n = np.array(e["normal"], float)
        if poly.contains(Point(*((p0 + p1) / 2 + n * .3))): n = -n
        out.append(((p0 + p1) / 2, n, e["len"], rd or 99))
    return sorted(out, key=lambda t: t[3])[:2]


def _near_road(pt):
    best = None
    for g, w in _roads():
        q = g.interpolate(g.project(Point(pt)))
        d = Point(pt).distance(q)
        if best is None or d < best[0]: best = (d, q, g, w)
    return best


def _tp(m, x, y, ang, lod=0):
    """Transformer kiosk (ТП): plastered box, louvre door, warning sign, gravel pad."""
    z = ground(x, y)
    Wd, Dp, H = 2.3, 1.6, 2.4
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dx, dy, nx, ny = ca, sa, -sa, ca
    def P(u, v): return (x + u * dx + v * nx, y + u * dy + v * ny)
    ring = [P(-Wd / 2, -Dp / 2), P(Wd / 2, -Dp / 2), P(Wd / 2, Dp / 2), P(-Wd / 2, Dp / 2)]
    m.prism("plaster", ring, z - .05, z + H, color="#c2bfb2")
    m.polygon("roof_bitumen", ring, z + H, color="#8b8a86")
    w = Wall(P(-Wd / 2, -Dp / 2), P(Wd / 2, -Dp / 2), z - .05, z + H)
    m.panel("metal_dark", w, .35, .12, Wd - .7, 1.9, -.05, "#5d6663")
    for i in range(6):
        m.panel("metal", w, .42, .28 + i * .28, Wd - .84, .1, -.08, "#78817d")
    a = w.at(Wd / 2 - .55, 1.35, .05); bq = w.at(Wd / 2 - .13, 1.35, .05); cq = w.at(Wd / 2 - .34, 2.0, .05)
    m.tri("flat", [a, bq, cq], None, "#d8b52a")
    m.drape("gravel", Polygon(ring).buffer(.6), .03, 2)


def _fence(m, a, b, gap=(0.5,)):
    a = np.asarray(a[:2], float); b = np.asarray(b[:2], float)
    L = float(np.hypot(*(b - a)))
    if L < 2: return
    u = (b - a) / L
    segs = []; s = 0.0
    for t in sorted(gap):
        c0, c1 = t * L - GATE_W / 2, t * L + GATE_W / 2
        if c0 - s > .8: segs.append((s, c0))
        s = max(s, c1)
    if L - s > .8: segs.append((s, L))
    for s0, s1 in segs:
        p0 = a + u * s0; p1 = a + u * s1
        n = max(1, int(math.ceil((s1 - s0) / POST_GAP)))
        for i in range(n + 1):
            q = p0 + u * ((s1 - s0) * i / n)
            if not _free(q[0], q[1], _SF, ok=("industrial", "bare", "yard", "grass", "path_unpaved")): continue
            z0 = ground(q[0], q[1]) - .05
            m.tube("metal", [(q[0], q[1], z0), (q[0], q[1], z0 + FENCE_H)], .035, 4, FENCE_COL)
        za, zb = ground(p0[0], p0[1]), ground(p1[0], p1[1])
        for hgt in (.45, .95):
            m.tube("metal", [(p0[0], p0[1], za + hgt), (p1[0], p1[1], zb + hgt)], .02, 4, FENCE_COL)


_SF = None


def build(cell, m, lod):
    global _SF
    if lod > 0: return
    _SF = surfaces(cell)
    sf = _SF
    hs = _hs()
    car = sf.get("carriageway")
    # 1. worn gravel paths from the plant doors to the road
    for b in D.in_cell("buildings", cell):
        for mid, n, ln, rd in _wall_pts(b):
            start = mid + n * .4
            nr = _near_road(start)
            if nr is None or nr[0] < 2.5 or nr[0] > 45: continue
            path = LineString([start, nr[1].coords[0]]).buffer(PATH_W / 2, cap_style=2)
            path = path.difference(hs).difference(car) if car is not None else path.difference(hs)
            if path.is_empty or path.area < 3: continue
            m.drape("gravel", path, dz=0.03, step=2, color="#98907e")
    # 2. transformer kiosks on free ground beside two plants
    for bid, ang in (("w166204716", 200), ("w166203638", 250)):
        b = D.by_id.get(bid)
        if not b: continue
        placed = False
        cands = list(_wall_pts(b))
        c0 = np.array([sum(np.array(r)[:2][0] for r in b["ring"]) / len(b["ring"]),
                       sum(np.array(r)[:2][1] for r in b["ring"]) / len(b["ring"])])
        cands.append((c0, np.array([0.3, -1.0]), 6, 9))
        for mid, n, ln, rd in cands:
            for off in (4.5, 6.0, 7.5):
                x, y = mid + n * off
                # the kiosk is 2.3 x 1.6 m: its corners must be clear of lanes too
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                corners = [(x + du * ca - dv * sa, y + du * sa + dv * ca)
                           for du in (-1.3, 1.3) for dv in (-1.0, 1.0)]
                if not all(_free(cx, cy, sf, ok=("industrial", "bare")) for cx, cy in corners): continue
                _tp(m, x, y, ang + rng(bid, "tp").uniform(-25, 25))
                placed = True; break
            if placed: break
    # 3. low wire fence around the two old workers' houses
    for hid in ("m2796819699", "m2782219729"):
        b = D.by_id.get(hid)
        if not b: continue
        R_ = np.array(b["ring"], float)
        x0, y0 = R_.min(0); x1, y1 = R_.max(0)
        e = 4.5
        cs = [np.array([x0 - e, y0 - e]), np.array([x1 + e, y0 - e]), np.array([x1 + e, y1 + e]), np.array([x0 - e, y1 + e])]
        # gate on the side facing the nearest road
        mid = (R_.min(0) + R_.max(0)) / 2
        nr = _near_road(mid)
        gate = 0
        if nr is not None:
            q = nr[1].coords[0]
            d = [np.hypot(*(cs[i] - q)) for i in range(4)]
            gate = int(np.argmin(d))
        for i in range(4):
            _fence(m, cs[i], cs[(i + 1) % 4], gap=(0.5,) if i == gate else ())


def place(cell):
    sf = surfaces(cell)
    hs = _hs()
    rr = rng(CELL, "place")
    trees = [p for p in D.points.get("tree", []) if p.get("cell") == CELL]
    # ---- street lamps on the service roads (none are mapped here)
    for g, w in _roads():
        s = 12.0
        while s < g.length - 6:
            q = g.interpolate(s); q2 = g.interpolate(min(g.length, s + 1.0))
            vx, vy = q2.x - q.x, q2.y - q.y; vl = math.hypot(vx, vy) or 1
            px, py = -vy / vl, vx / vl
            for sgn in (1, -1):
                x, y = q.x + px * sgn * (w / 2 + 1.4), q.y + py * sgn * (w / 2 + 1.4)
                if _free(x, y, sf, ok=("industrial", "bare", "grass", "yard", "pavement", "path_paved")):
                    cx, cy = g.interpolate(g.project(Point(x, y))).coords[0]
                    yield "lights/lamp_conc", x, y, _z(sf, x, y), math.degrees(math.atan2(cy - y, cx - x)), 1.0
                    s += 30
                    break
            s += 30
    # ---- cars parked in the yards along the road-facing walls
    for b in D.in_cell("buildings", cell):
        n_car = 0
        for mid, nrm, ln, rd in _wall_pts(b):
            tang = np.array([nrm[1], -nrm[0]])
            for t in np.arange(-ln / 2 + 2.5, ln / 2 - 2.5, 2.8):
                if rr.random() < .35: continue
                for off in (2.6, 3.6, 4.6, 5.6):
                    x, y = mid + tang * t + nrm * off
                    if not _free(x, y, sf, ok=("industrial", "bare", "yard", "parking", "grass")): continue
                    nr = _near_road((x, y))
                    if nr is None or nr[0] > 22: continue
                    if any(math.hypot(x - p["x"], y - p["y"]) < 3.0 for p in trees): continue
                    g = nr[2]; s = g.project(Point(x, y))
                    q1 = g.interpolate(s).coords[0]; q2 = g.interpolate(min(g.length, s + 1)).coords[0]
                    rot = math.degrees(math.atan2(q2[1] - q1[1], q2[0] - q1[0]))
                    yield "vehicles/" + rr.choice(CAR_NAMES), x, y, _z(sf, x, y), rot, 1.0
                    n_car += 1
                    break
            if n_car >= 3: break
    # ---- waste container groups beside the warehouses
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("warehouse", "industrial"): continue
        for mid, nrm, ln, rd in _wall_pts(b):
            tang = np.array([nrm[1], -nrm[0]])
            for k in range(rr.randint(2, 4)):
                for off in (2.2, 3.0, 3.8):
                    x, y = mid + tang * (rr.uniform(-2, 2) + k * 2.9) + nrm * off
                    if _free(x, y, sf, ok=("industrial", "bare", "yard")): break
                else: continue
                yield "furniture/container" if rr.random() < .7 else "furniture/container_green", x, y, _z(sf, x, y), math.degrees(math.atan2(tang[1], tang[0])), 1.0
    # ---- benches under the street trees, bins and a bike rack at the offices
    n = 0
    for p in trees[::17]:
        if n >= 5: break
        x, y = p["x"], p["y"]; d = p.get("road_dir") or 0
        x += 1.8 * math.cos(math.radians(d + 90)); y += 1.8 * math.sin(math.radians(d + 90))
        if not _free(x, y, sf, ok=("grass", "yard", "pavement", "path_paved")): continue
        yield "furniture/bench_iron", x, y, _z(sf, x, y), d + 90, 1.0
        n += 1
    for bid in ("w166204615", "w166203638", "w166204697"):
        b = D.by_id.get(bid)
        if not b: continue
        for mid, nrm, ln, rd in _wall_pts(b)[:1]:
            tang = np.array([nrm[1], -nrm[0]])
            for k in range(-2, 3):
                x, y = mid + tang * (k * 1.5) + nrm * 1.1
                if not _free(x, y, sf, ok=("pavement", "path_paved", "industrial", "bare")): continue
                yield "furniture/bollard", x, y, _z(sf, x, y), 0, 1.0
            x, y = mid + tang * 3.0 + nrm * 1.6
            if _free(x, y, sf, ok=("pavement", "path_paved", "industrial", "bare")):
                yield "furniture/bin_steel", x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
    b = D.by_id.get("w166204615")
    if b:
        for mid, nrm, ln, rd in _wall_pts(b)[:1]:
            tang = np.array([nrm[1], -nrm[0]])
            x, y = mid + tang * 5.0 + nrm * 2.2
            if _free(x, y, sf, ok=("pavement", "path_paved", "industrial", "bare")):
                yield "furniture/bike_rack", x, y, _z(sf, x, y), math.degrees(math.atan2(tang[1], tang[0])), 1.0
    # ---- picnic table + bench in the tree grove south of the plants
    g = sf.get("grass")
    if g is not None and not g.is_empty:
        parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        big = max(parts, key=lambda q: q.area)
        c = big.centroid
        x, y = c.x, c.y - 6
        if _free(x, y, sf, ok=("grass",)):
            yield "furniture/picnic_table", x, y, _z(sf, x, y), rr.uniform(0, 360), 1.0
            yield "furniture/bench_iron", x + 3.2, y + .4, _z(sf, x + 3.2, y + .4), rr.uniform(0, 360), 1.0
    # ---- shrubs in the two house gardens
    for hid in ("m2796819699", "m2782219729"):
        b = D.by_id.get(hid)
        if not b: continue
        R_ = np.array(b["ring"], float)
        x0, y0 = R_.min(0); x1, y1 = R_.max(0)
        n_shrub = 0
        for _ in range(60):
            if n_shrub >= 7: break
            x = rr.uniform(x0 - 3.5, x1 + 3.5); y = rr.uniform(y0 - 3.5, y1 + 3.5)
            if not _free(x, y, sf, ok=("industrial", "bare", "yard", "grass")): continue
            if any(math.hypot(x - p["x"], y - p["y"]) < 2.0 for p in trees): continue
            yield "trees/shrub", x, y, _z(sf, x, y), rr.uniform(0, 360), rr.uniform(.8, 1.2)
            n_shrub += 1