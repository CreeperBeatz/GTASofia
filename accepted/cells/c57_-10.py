"""c57_-10: courtyards of the Druzhba 2 panel blocks 319-324 and 311A.
Worn dirt paths from every staircase door to the pavement, benches by the doors,
the mapped playground gets its steel and benches."""
import math
import shapely
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

PATH_W = 1.3          # worn path width people actually cut
PATH_DZ = 0.03
SOIL = "#c8bda9"      # very light tint over the soil texture: dry dust, not mud


def _uni(sf, keys):
    g = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
    return shapely.union_all(g) if g else shapely.Polygon()


def _entrances(cell):
    out = []
    for b in D.in_cell("buildings", cell):
        ring = b["ring"]
        for e in b.get("entrances") or []:
            if e.get("kind") != "staircase": continue
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.dist(p0, p1)
            if L < 1: continue
            t = (e.get("at") or 0) / L
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            dx, dy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            out.append((b["id"], x, y, dy, -dx))       # ccw ring: (dy,-dx) is outward
    return out


def _worn(m, cell, sf, bx, a, b, r):
    """one worn path a->b: a slightly curved strip with a few wider worn spots"""
    line = LineString([a, b])
    if line.length < 3: return
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    px, py = -dy / L, dx / L
    pts = [a]
    for t in (.3, .5, .7):
        pts.append((a[0] + dx * t + px * r.uniform(-1.2, 1.2), a[1] + dy * t + py * r.uniform(-1.2, 1.2)))
    pts.append(b)
    curve = LineString(pts)
    g = curve.buffer(PATH_W / 2, cap_style=2)
    for _ in range(max(2, int(L / 12))):          # worn spots, a little wider where people turn
        pt = curve.interpolate(r.random() * curve.length)
        g = g.union(Point(pt.x, pt.y).buffer(r.uniform(.5, .95)))
    g = g.difference(_uni(sf, ("carriageway", "building", "water", "cut")))
    g = g.intersection(bx)
    if g.is_empty: return
    m.drape("soil", g, PATH_DZ, 3.0, color=SOIL)


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    bx = cell_box(cell)
    paved = _uni(sf, ("path_paved", "pavement", "cycleway"))
    shapely.prepare(paved)
    r = rng(cell, "paths")
    for _bid, x, y, nx, ny in _entrances(cell):
        a = (x + nx * .9, y + ny * .9)
        if paved.is_empty: continue
        near = nearest_points(Point(a), paved)[1]
        if nearest_points(Point(a), paved)[0].distance(near) > 45: continue
        _worn(m, cell, sf, bx, a, (near.x, near.y), r)


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "furn")
    bx = cell_box(cell)
    polys = [b.poly() for b in D.in_cell("buildings", cell)]

    def ok(x, y):
        pt = Point(x, y)
        if not bx.buffer(1).covers(pt): return False
        if R.in_lane(x, y, .3): return False
        return not any(p.buffer(.3).covers(pt) for p in polys)

    def z(x, y):
        pt = Point(x, y)
        for k in ("pavement", "path_paved", "cycleway"):
            g = sf.get(k)
            if g is not None and g.covers(pt): return float(ground(x, y)) + .13
        return float(ground(x, y)) + .06

    # benches by a few staircase doors, back to the block, facing the yard
    for bid, x, y, nx, ny in _entrances(cell):
        if r.random() < .45: continue
        side = r.choice((-1, 1))
        px, py = -ny, nx
        bx0, by0 = x + nx * 3.2 + px * side * r.uniform(1.5, 4.0), y + ny * 3.2 + py * side * r.uniform(1.5, 4.0)
        if not ok(bx0, by0): continue
        yield "furniture/bench_iron" if r.random() < .5 else "furniture/bench", bx0, by0, z(bx0, by0), \
            math.degrees(math.atan2(-ny, -nx)) + r.uniform(-8, 8), 1.0

    # the mapped playground gets its steel and benches; the mapped point can sit on
    # the little shed that stands in it, so walk to the next open spot
    for p in D.points.get("playground", []):
        if p["cell"] != cell: continue
        x, y = p["x"], p["y"]
        for dx, dy in ((0, 0), (-4, -6), (-6, -3), (-2, -8), (3, -7)):
            if ok(x + dx, y + dy): x, y = x + dx, y + dy; break
        else:
            continue
        for nm, ddx, ddy, rot in (("furniture/swing", -2.0, 1.0, r.uniform(0, 180)),
                                  ("furniture/slide", 2.5, -1.0, r.uniform(0, 360)),
                                  ("furniture/climbing_frame", 1.0, 3.0, r.uniform(0, 180)),
                                  ("furniture/bench_iron", -4.5, -2.5, 20.0),
                                  ("furniture/bin_steel", 4.5, -2.0, 0.0)):
            if ok(x + ddx, y + ddy):
                yield nm, x + ddx, y + ddy, z(x + ddx, y + ddy), rot, 1.0