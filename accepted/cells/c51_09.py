"""Cell c51_09: the freight sheds north of Източна тангента.  Four low warehouses
around a service-road loop: concrete aprons on the door sides, a worn dirt ribbon
along the kerb where the walkers go, oil stains under the doors, a row of delivery
vans by the big shed, grey containers in the DHL yard, and the lamps this road has
been missing.  The huge industrial slabs are the ground modules'."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as SBox
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ------------------------------------------------------------------ shared helpers (copied, cell files stand alone)
def _sf(cell):
    return surfaces(cell)

def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None

def _lanes(cell):
    near = shapely.box(*D.cells[cell]["bounds"]).buffer(80)
    ln = [R.line(r).buffer(r["width"] / 2, cap_style=2) for r in R.drivable() if R.line(r).intersects(near)]
    return unary_union(ln) if ln else SBox(1e9, 1e9, 1e9 + 1, 1e9 + 1)

def _road_edge(b):
    E = [e for e in (b.get("edges") or []) if e["party"] < .5 and e["len"] > 2.4]
    if not E:
        return None
    return min(E, key=lambda t: t.get("road_dist", 99))["i"]

def _apron_poly(b, w, lanes, box):
    ring = [tuple(p) for p in b["ring"]]
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    if a < 0:
        ring = ring[::-1]
    i = _road_edge(b)
    if i is None:
        return None
    i %= len(ring)
    p, q = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
    d = q - p
    L = math.hypot(*d)
    if L < 2.4:
        return None
    d /= L
    n = np.array([d[1], -d[0]])
    poly = Polygon([p - d * .8, q + d * .8, q + d * .8 + n * w, p - d * .8 + n * w])
    poly = poly.intersection(box).difference(lanes)
    return poly if poly.is_empty is False and poly.area > 4 else None

CONC = ("#b5b1a6", "#aaa69b", "#bcb8ac")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")

def _apron(m, poly, r):
    m.drape("concrete", poly, .13, 3.0, r.choice(CONC))
    for _ in range(r.randint(2, 4)):
        x0, y0, x1, y1 = poly.bounds
        pu = r.uniform(x0, max(x0 + .5, x1 - 2.5))
        pv = r.uniform(y0, max(y0 + .5, y1 - 2.5))
        pw, ph = r.uniform(1.5, 3.5), r.uniform(1.2, 2.5)
        sq = SBox(pu, pv, pu + pw, pv + ph).intersection(poly)
        if sq.is_empty or sq.area < 1:
            continue
        m.drape(r.choice(("asphalt_old", "concrete")), sq, .15, 2.0, r.choice(("#8f8b81", "#9d998f", "#c6c2b8")))

def _ribbon(m, pts, w, dz, mat, tint, r, npatch=3):
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, 2.0, tint)
    for _ in range(npatch):
        t = r.random()
        p = line.interpolate(t * line.length)
        s = r.uniform(1.0, 2.4)
        q = SBox(p.x - s / 2, p.y - s / 2, p.x + s / 2, p.y + s / 2).intersection(g)
        if q.is_empty or q.area < .4:
            continue
        m.drape(mat, q, dz + .02, 2.0, r.choice(DIRT))

# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod != 0:
        return
    r = rng(cell, "details")
    lanes = _lanes(cell)
    box = cell_box(cell).buffer(1.5)
    sf = _sf(cell)

    for bid, w in (("w166204339", 8.0), ("w166203872", 8.0), ("w166203834", 6.0), ("w1217793893", 6.0)):
        poly = _apron_poly(D.by_id[bid], w, lanes, box)
        if poly is not None:
            _apron(m, poly, r)
            cx, cy = poly.centroid.x, poly.centroid.y
            for _ in range(r.randint(2, 4)):
                ox, oy = cx + r.uniform(-10, 10), cy + r.uniform(-10, 10)
                if _cls(sf, ox, oy) in (None, "carriageway", "building"):
                    continue
                m.drape("flat", SBox(ox, oy, ox + r.uniform(.5, 1.4), oy + r.uniform(.3, .8)), .16, 2.0, "#6f6b62")

    # worn dirt ribbon along the kerb of the unclassified road, yard side
    _ribbon(m, [(8492, 252), (8512, 244), (8532, 236), (8552, 228), (8572, 220)], 1.7, .10, "gravel", "#b6aa94", r)
    # and a short paved link from the kerb to the DHL door
    _ribbon(m, [(8508, 246), (8500, 240), (8492, 234)], 1.8, .13, "paving_slab", "#c6c2b8", r, 2)

# ------------------------------------------------------------------ place
def place(cell):
    box = cell_box(cell)
    lanes = _lanes(cell)
    sf = _sf(cell)
    # lamps along the unclassified road, arm over the carriageway
    for r in D.in_cell("roads", cell):
        if r["id"] != "w42499593":
            continue
        ln = LineString([tuple(p[:2]) for p in r["pts"]])
        for s in np.arange(16, ln.length - 4, 40):
            p = ln.interpolate(s)
            p2 = ln.interpolate(min(s + 1, ln.length))
            d = np.array([p2.x - p.x, p2.y - p.y])
            d /= max(1e-6, math.hypot(*d))
            n = np.array([d[1], -d[0]])
            for side in (1, -1):
                x, y = p.x + n[0] * side * 5.8, p.y + n[1] * side * 5.8
                if not box.contains(Point(x, y)) or lanes.contains(Point(x, y)):
                    continue
                if _cls(sf, x, y) in ("building", "water"):
                    continue
                yield "lights/lamp_steel", x, y, ground(x, y), math.degrees(math.atan2(-n[1] * side, -n[0] * side)), 1.0
                break
    # delivery vans in a row beside the big shed's apron (footprint-checked spots)
    for i, (vx, vy) in enumerate(((8521.3, 249.6), (8521.3, 255.6), (8521.3, 261.6))):
        if _cls(sf, vx, vy) not in (None, "yard", "industrial", "bare") or lanes.contains(Point(vx, vy)):
            continue
        yield "vehicles/ducato", vx, vy, ground(vx, vy), 105 + i * 4, 1.0
    # grey containers in the DHL yard, bins at the two doors
    for i, (cx, cy) in enumerate(((8496.0, 212.0), (8496.0, 222.0))):
        if not lanes.contains(Point(cx, cy)):
            yield "furniture/container" if i else "furniture/container_green", cx, cy, ground(cx, cy), 0, 1.0
    for bx, by in ((8494.5, 231.5), (8516.0, 236.0)):
        if not lanes.contains(Point(bx, by)):
            yield "furniture/bin_steel", bx, by, ground(bx, by), 0, 1.0