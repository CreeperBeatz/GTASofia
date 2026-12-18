"""Cell c50_08: the logistics fringe of Източна тангента.  The ground modules already
lay the industrial slabs and the service roads; what they leave empty is the ground
people actually use: concrete aprons in front of the two warehouse halls and the
shop row, worn dirt ribbons between the bus stop and the doors, oil stains under
the loading doors, and the first street lamps on this road.  Nothing in a lane,
nothing inside a building."""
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
    """Edge index the hall archetype puts its loading doors on: nearest mapped street."""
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
    """Concrete pad + a few worn pours on top."""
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
        return                                    # lod 1: the slabs are the ground modules' job
    r = rng(cell, "details")
    lanes = _lanes(cell)
    box = cell_box(cell).buffer(1.5)
    sf = _sf(cell)

    # concrete aprons: two halls, the 2-floor depot and the shop row
    for bid, w in (("m2834320054", 8.0), ("m2831220076", 7.0), ("m2828720107", 5.0), ("m2825720001", 5.0)):
        poly = _apron_poly(D.by_id[bid], w, lanes, box)
        if poly is not None:
            _apron(m, poly, r)
            # oil stains under the loading doors
            cx, cy = poly.centroid.x, poly.centroid.y
            for _ in range(r.randint(2, 4)):
                ox, oy = cx + r.uniform(-6, 6), cy + r.uniform(-6, 6)
                if _cls(sf, ox, oy) in (None, "carriageway", "building"):
                    continue
                m.drape("flat", SBox(ox, oy, ox + r.uniform(.5, 1.4), oy + r.uniform(.3, .8)), .16, 2.0, "#6f6b62")

    # worn dirt ribbons people take: bus stop -> hall courts -> the old houses at the fringe
    _ribbon(m, [(8308, 62), (8314, 68), (8321, 75), (8327, 80)], 1.6, .10, "gravel", "#b6aa94", r)
    _ribbon(m, [(8309, 61), (8321, 54), (8333, 47), (8343, 42)], 1.8, .10, "gravel", "#b2a690", r)
    _ribbon(m, [(8277, 43), (8268, 47), (8259, 50), (8253, 50)], 1.4, .10, "gravel", "#b6aa94", r)
    # a paved footpath along the kerb between the two bus stops and the shop row
    _ribbon(m, [(8309, 63), (8300, 68), (8290, 74), (8282, 78)], 1.8, .13, "paving_slab", "#c6c2b8", r, 2)

# ------------------------------------------------------------------ place
def place(cell):
    box = cell_box(cell)
    lanes = _lanes(cell)
    sf = _sf(cell)
    # first lamps on this road: one curved arm per ~42 m, arm over the carriageway
    for r in D.in_cell("roads", cell):
        if r["id"] != "w259897613":
            continue
        ln = LineString([tuple(p[:2]) for p in r["pts"]])
        for s in np.arange(22, ln.length - 4, 42):
            p = ln.interpolate(s)
            p2 = ln.interpolate(min(s + 1, ln.length))
            d = np.array([p2.x - p.x, p2.y - p.y])
            d /= max(1e-6, math.hypot(*d))
            n = np.array([d[1], -d[0]])
            x, y = p.x + n[0] * 6.2, p.y + n[1] * 6.2
            if not box.contains(Point(x, y)) or lanes.contains(Point(x, y)):
                continue
            if _cls(sf, x, y) in ("building", "water"):
                continue
            rot = math.degrees(math.atan2(-n[1], -n[0]))     # arm points back over the road
            yield "lights/lamp_steel", x, y, ground(x, y), rot, 1.0
    # bus stop: a bench and a bin a few metres from the shelter
    for bx, by in ((8306.0, 60.0), (8274.5, 41.0)):
        if not lanes.contains(Point(bx, by)):
            yield "furniture/bench_iron", bx, by, ground(bx, by), 140, 1.0
            yield "furniture/bin_steel", bx + 2.6, by + 1.2, ground(bx + 2.6, by + 1.2), 0, 1.0
    # grey containers by the big hall's wall, in line with the yard (footprint-checked spots)
    for i, (cx, cy) in enumerate(((8321.2, 51.5), (8327.2, 46.5))):
        if not lanes.contains(Point(cx, cy)):
            yield "furniture/container" if i else "furniture/container_green", cx, cy, ground(cx, cy), 135, 1.0
    # delivery vans on the depot aprons
    for bid in ("m2831220076", "m2834320054"):
        poly = _apron_poly(D.by_id[bid], 8.0, lanes, box.buffer(1.5))
        if poly is None:
            continue
        cx, cy = poly.centroid.x, poly.centroid.y
        for k in (-1, 1):
            vx, vy = cx + k * 3.0, cy + k * 1.5
            if _cls(sf, vx, vy) not in (None, "yard", "industrial", "bare") or lanes.contains(Point(vx, vy)):
                continue
            yield "vehicles/ducato", vx, vy, ground(vx, vy), 140 + k * 10, 1.0