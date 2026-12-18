"""c01_07: the hospital quarter and the Vlaya river (Владайска река) running through it.

Paved forecourts on the road side of the hospital wards, a gravel apron at the pumping
house m206 between its two settling ponds, and benches along both river banks.
Everything is placed from the real surfaces and never enters roads, water or buildings.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, kit

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_BANK = ("grass", "yard", "bare", "path_unpaved", "pavement", "path_paved")


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon everything may stand on (yards, grass, bare ground, minus the roads)."""
    sf = surfaces(cell)
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved", "path_unpaved", "industrial", "parking"))
    free = U(("yard", "grass", "bare")).difference(blocked).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p): return k
    return None


def _front_edge(b):
    """the outer edge closest to a road: (mx, my, nx, ny, L) with the normal pointing away from the building."""
    ring = b.ring
    E = {e["i"]: e for e in b.edges}
    best, bd = None, 1e9
    cx = sum(pt[0] for pt in ring) / len(ring); cy = sum(pt[1] for pt in ring) / len(ring)
    for i in range(len(ring)):
        e = E.get(i)
        if e is None: continue
        d = e.get("road_dist")
        if d is None or d > 16 or d >= bd: continue
        p, q = ring[i], ring[(i + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 4: continue
        nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L          # ring is ccw -> outward
        if nx * (mx - cx) + ny * (my - cy) < 0: nx, ny = -nx, -ny
        best, bd = (mx, my, nx, ny, L), d
    return best


def build(cell, m, lod):
    if lod > 0: return
    sf, free = _site(cell)
    box = cell_box(cell)

    # ---- paved forecourts on the road side of the hospital wards
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "hospital": continue
        f = _front_edge(b)
        if not f: continue
        mx, my, nx, ny, L = f
        cx2, cy2 = mx + nx * 3.0, my + ny * 3.0                   # a patch 3 m out from the edge
        fore = sbox(cx2 - 5, cy2 - 5, cx2 + 5, cy2 + 5).intersection(free).intersection(box)
        if fore.is_empty or fore.area < 12: continue
        m.drape("paving_slab", fore, .13, 2.0)
        # two planters flanking the middle of the front
        for s in (-1, 1):
            px, py = mx + nx * 1.8 - ny * s * 2.0, my + ny * 1.8 + nx * s * 2.0
            if _cls(sf, px, py) is None or _cls(sf, px, py) in _BLOCK: continue
            z = ground(px, py)
            m.box("concrete", (px, py, z + .3), (1.4, .6, .6), rot=math.degrees(math.atan2(ny, nx)), color="#b9b4a6")
            kit.add(m, "tree/shrub", 0, pos=(px, py, z + .55), rot=0, scale=.38)

    # ---- pumping house m206 between its two ponds: gravel apron on the south bank
    for b in D.in_cell("buildings", cell):
        if b.id != "m206": continue
        apron = b.poly().buffer(3.0).difference(b.poly().buffer(.2)).intersection(free).intersection(box)
        if not apron.is_empty and apron.area > 8:
            m.drape("gravel", apron, .08, 2.5)


def place(cell):
    sf, free = _site(cell)
    def ok(x, y, want=None):
        c = _cls(sf, x, y)
        return c is not None and c not in _BLOCK and c in _BANK and (want is None or c in want)
    def z(x, y):
        c = _cls(sf, x, y)
        return float(ground(x, y)) + _DZ.get(c, 0.0)
    out = []
    r = rng("c01_07", "river")

    # ---- benches on both banks of the river, looking at the water
    w = sf.get("water")
    if w is not None and not w.is_empty:
        river = max(_polys(w), key=lambda p: p.area)
        for y in (-146.0, -122.0, -98.0, -74.0, -50.0, -26.0, -8.0):
            hit = river.intersection(LineString([(-1530, y), (-1420, y)]))
            if hit.is_empty: continue
            x0, x1 = hit.bounds[0], hit.bounds[2]
            if x1 - x0 < 4: continue                                   # only where the river is really wide
            for side in (-1, 1):                                       # -1 = west bank, +1 = east bank
                if r.random() < .35: continue
                bx = (x0 if side < 0 else x1) + side * r.uniform(2.0, 3.2)
                by = y + r.uniform(-3, 3)
                rot = (0 if side < 0 else 180) + r.uniform(-14, 14)    # face the water
                if not ok(bx, by): continue
                out.append(("furniture/bench", bx, by, z(bx, by), rot, 1.0))
        # bins a little apart from the benches
        for bx, by in [(-1502, -134), (-1481, -92), (-1459, -52), (-1444, -18)]:
            if ok(bx, by, ("grass", "yard", "pavement", "path_paved")):
                out.append(("furniture/bin_steel", bx, by, z(bx, by), 0, 1.0))

    # ---- hospital forecourts: a bench and a bin in front of each ward that faces a road
    for b in D.in_cell("buildings", cell):
        if b.get("kind") != "hospital": continue
        f = _front_edge(b)
        if not f: continue
        mx, my, nx, ny, L = f
        for s in (-1, 1):
            bx, by = mx + nx * 3.0 - ny * s * 1.6, my + ny * 3.0 + nx * s * 1.6
            if ok(bx, by, ("pavement", "path_paved", "yard", "grass", "bare")):
                out.append(("furniture/bench_iron", bx, by, z(bx, by), math.degrees(math.atan2(ny, nx)), 1.0))
                break
        tx, ty = mx + nx * 4.5 + ny * 2.2, my + ny * 4.5 - nx * 2.2
        if ok(tx, ty):
            out.append(("furniture/bin_steel", tx, ty, z(tx, ty), 0, 1.0))
    # bike racks where the west ward meets the road
    for bx, by in [(-1551, -86), (-1549, -70)]:
        if ok(bx, by, ("yard", "pavement", "path_paved", "grass")):
            out.append(("furniture/bike_rack", bx, by, z(bx, by), 90, 1.0))
    return out