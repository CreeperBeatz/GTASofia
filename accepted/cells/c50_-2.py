"""c50_-2 (Druzhba NW edge, бул. Христофор Колумб / service road): the old shop rows
with their parking apron, the car-repair corner and the bare construction field to the
west. Detail: cars parked along the shop fronts, bins and crates by the doors, worn
gravel tracks across the bare ground, a few concrete blocks as makeshift seats."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, roads, cell_box, surfaces

# ---- small helpers (copied into every cell file, they must stand alone) ----
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "yard": .06, "wood": .06,
       "playground": .06, "flowerbed": .06, "pitch": .06}
_HS = {}


def _cls(cell, x, y):
    for k, g in surfaces(cell).items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _z(cell, x, y, extra=0.0):
    return float(ground(x, y)) + _DZ.get(_cls(cell, x, y), .02) + extra


def _hs(cell):
    """Union of building footprints near this cell (shrunk 30 cm), built once."""
    if cell not in _HS:
        near = cell_box(cell).buffer(30)
        ps = [Polygon(b["ring"]).buffer(-.3) for b in D.buildings if Polygon(b["ring"]).intersects(near)]
        _HS[cell] = shapely.union_all(ps) if ps else Point(1e9, 1e9)
    return _HS[cell]


def _clear(cell, x, y, pad=.8):
    """True where a prop may stand: out of the traffic lanes and out of buildings."""
    if roads.in_lane(x, y, pad):
        return False
    return not _hs(cell).contains(Point(x, y))


def _near_roads(cell, maxd=45):
    out = []
    bx = cell_box(cell).buffer(maxd)
    for r in roads.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        ln = roads.line(r)
        if ln.intersects(bx):
            out.append(ln)
    return out


def _front(b, ln):
    """The ring edge of b closest to the road line ln, with its outward normal."""
    cx, cy = b["centre"]
    best, bd = None, 1e9
    ring = [tuple(p) for p in b["ring"]]
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        seg = LineString([p, q])
        d = seg.distance(ln)
        if d < bd:
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            nx, ny = mid[0] - cx, mid[1] - cy
            nl = math.hypot(nx, ny) or 1
            best, bd = (p, q, (nx / nl, ny / nl), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 180), d
    return best


CARS = ["punto", "compact", "hatch", "logan", "saloon", "wagon", "vaz", "suzuki", "tucson", "taxi"]


def place(cell):
    r = rng(cell, "detail")
    hs = _hs(cell)
    roads_near = _near_roads(cell)
    for b in D.in_cell("buildings", cell):
        kind = b["kind"]
        if kind not in ("yes", "retail", "restaurant", "commercial"):
            continue
        # nearest street-side road, its front edge
        tgt = None
        for ln in roads_near:
            d = ln.distance(Point(*b["centre"]))
            if d < 60 and (tgt is None or d < tgt[0]):
                tgt = (d, ln)
        if tgt is None:
            continue
        f = _front(b, tgt[1])
        if f is None:
            continue
        p, q, n, ang = f
        L = math.dist(p, q)
        if L < 8:
            continue
        # parked cars in the strip between kerb and shop door
        ncar = max(1, int(L // 11))
        for i in range(ncar):
            t = (i + .5) / ncar + r.uniform(-.02, .02)
            x = p[0] + (q[0] - p[0]) * t + n[0] * r.uniform(3.2, 4.6)
            y = p[1] + (q[1] - p[1]) * t + n[1] * r.uniform(3.2, 4.6)
            if not _clear(cell, x, y, 1.1) or hs.contains(Point(x, y)):
                continue
            nm = CARS[r.randrange(len(CARS))]
            rot = ang + (180 if r.random() < .5 else 0) + r.uniform(-3, 3)
            yield f"vehicles/{nm}", x, y, _z(cell, x, y), rot, 1.0
        # bins near the doors
        for i in range(max(1, int(L // 18))):
            t = (i + .3) / max(1, int(L // 18))
            x = p[0] + (q[0] - p[0]) * t + n[0] * 1.3
            y = p[1] + (q[1] - p[1]) * t + n[1] * 1.3
            if _clear(cell, x, y, .5):
                yield "furniture/bin_steel", x, y, _z(cell, x, y), r.uniform(0, 360), 1.0
    # a couple of concrete blocks and a bench by the west shop corner
    for x, y, rot, nm in ((8331, -1946, 30, "furniture/block"), (8327, -1943, 200, "furniture/block"),
                          (8334, -1948, 35, "furniture/bench_iron")):
        if _clear(cell, x, y, .8):
            yield nm, x, y, _z(cell, x, y), rot, 1.0


def build(cell, m, lod):
    bx = cell_box(cell)
    sf = surfaces(cell)
    bare = sf.get("bare")
    if bare is not None and not bare.is_empty:
        # worn gravel tracks across the bare construction field, toward the shop row
        for a, b_, w in (((8330, -1928), (8296, -1916), 1.5), ((8296, -1916), (8252, -1898), 1.2),
                         ((8296, -1916), (8276, -1940), 1.0)):
            g = LineString([a, b_]).buffer(w, join_style=2).intersection(bare).intersection(bx)
            if g.is_empty or g.area < 4:
                continue
            m.drape("gravel", g, dz=.03, step=2, color="#a3977f" if lod < 2 else None)
    if lod >= 2:
        return
    # kerb-side worn apron in front of the car repair: darker asphalt where the yard is
    ind = sf.get("yard") or sf.get("industrial")
    if ind is not None and not ind.is_empty:
        g = Point(8378, -1806).buffer(9).intersection(ind).intersection(bx)
        if not g.is_empty and g.area > 6:
            m.drape("asphalt_old", g, dz=.02, step=2, color="#8f8d88")