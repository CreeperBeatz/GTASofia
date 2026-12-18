"""c19_13 details: the forecourt of the district court along Shandor Petofi, the fitness
corner at the west edge of Madarska gradinka, gravel paths through the big courtyards,
benches along the park paths, a bin at the garage and the parking."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, roads

GRAVEL_Z = 0.09          # yard is draped at 0.06
PLAZA_Z = 0.13           # same level as the pavement modules
PATH_W = 2.6
SKIP = ("building", "carriageway", "pavement", "path_paved", "playground", "steps", "tram_bed", "parking", "cycleway")
RAISE = ("pavement", "path_paved", "cycleway", "steps")


def _courtyard_path(m, yard, r):
    poly = yard
    mrr = poly.minimum_rotated_rectangle
    co = list(mrr.exterior.coords)
    best, ba = 0, 0
    for i in range(len(co) - 1):
        d = math.hypot(co[i + 1][0] - co[i][0], co[i + 1][1] - co[i][1])
        if d > best: best, ba = d, math.atan2(co[i + 1][1] - co[i][1], co[i + 1][0] - co[i][0])
    c = poly.centroid
    ca, sa = math.cos(ba), math.sin(ba)
    h = best * 0.55
    seg = LineString([(c.x - ca * h, c.y - sa * h), (c.x + ca * h, c.y + sa * h)])
    strip = seg.buffer(PATH_W / 2, cap_style="flat").intersection(poly.buffer(-2.0))
    if strip.is_empty or strip.area < 12: return
    m.drape("gravel", strip, GRAVEL_Z, 4, "#c8c2b4" if r.random() < .5 else "#b8b2a4")


def _court_forecourt(m, sf, clear):
    """Paved strip between Shandor Petofi and the court, on the north-east side of the road."""
    seg = LineString([(2064, 1133), (2141, 1050)])
    dx, dy = seg.coords[1][0] - seg.coords[0][0], seg.coords[1][1] - seg.coords[0][1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n, dx / n                       # north-east normal (towards the court)
    if nx < 0: nx, ny = -nx, -ny
    p0, p1 = seg.coords[0], seg.coords[1]
    quad = [p0, p1, (p1[0] + nx * 17, p1[1] + ny * 17), (p0[0] + nx * 17, p0[1] + ny * 17)]
    plaza = shapely.Polygon(quad).intersection(seg.buffer(21).union(seg.buffer(6)))
    plaza = plaza.difference(seg.buffer(6.5))
    if clear is not None: plaza = plaza.difference(clear)
    plaza = plaza.intersection(shapely.Polygon([(2000, 1000), (2200, 1000), (2200, 1200), (2000, 1200)]))
    if plaza.is_empty or plaza.area < 40: return
    m.drape("paving_slab", plaza, PLAZA_Z, 4)


def _fitness_pad(m, sf, clear):
    g = None
    for a in D.areas:
        if a.get("cell") == "c19_13" and a.get("kind") == "leisure=fitness_station":
            g = shapely.Polygon(a["ring"])
    if g is None: return
    g = g.intersection(sbox(2000, 1000, 2200, 1200))
    if clear is not None: g = g.difference(clear)
    if g.is_empty: return
    m.drape("gravel", g, GRAVEL_Z, 4, "#c4beb0")


def build(cell, m, lod):
    if lod: return
    sf = surfaces(cell)
    clear = None
    for k in SKIP:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            clear = g if clear is None else clear.union(g)
    _court_forecourt(m, sf, clear)
    _fitness_pad(m, sf, clear)
    yards = sf.get("yard")
    if yards is None or yards.is_empty: return
    parts = yards.geoms if hasattr(yards, "geoms") else [yards]
    court = D.by_id.get("w255054878")
    for i, y in enumerate(sorted(parts, key=lambda g: -g.area)):
        if y.area < 260: continue
        if court is not None and y.intersects(shapely.Polygon(court["ring"]).buffer(6)): continue   # the forecourt is there
        _courtyard_path(m, y, rng(cell, "court", i))


# ---------------------------------------------------------------- props
def _z_on(x, y, sf):
    pt = Point(x, y)
    for k in RAISE:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt): return ground(x, y) + .13
    for k in ("parking", "carriageway"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(pt): return ground(x, y)
    return ground(x, y) + .06


def place(cell):
    sf = surfaces(cell)
    bx = cell_box(cell)
    def ok(x, y):
        if not bx.contains(Point(x, y)): return False
        if roads.in_lane(x, y, .3): return False
        for k in ("building", "carriageway", "playground", "steps", "tram_bed", "water"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)): return False
        return True

    # ---- court forecourt inside the fence: benches facing the court entrance, bins at the ends
    seg = LineString([(2064, 1133), (2141, 1050)])
    dx, dy = seg.coords[1][0] - seg.coords[0][0], seg.coords[1][1] - seg.coords[0][1]
    n = math.hypot(dx, dy)
    nx, ny = -dy / n, dx / n
    if nx < 0: nx, ny = -nx, -ny
    court = D.by_id["w255054878"]
    cx, cy = court["centre"]
    for s in (0.22, 0.40, 0.58, 0.76):
        p = seg.interpolate(s, normalized=True)
        r = rng(cell, "fore", round(s * 100))
        bxx, byy = p.x + nx * (11 + r.uniform(-1, 1)), p.y + ny * (11 + r.uniform(-1, 1))
        if ok(bxx, byy):
            rot = math.degrees(math.atan2(cy - byy, cx - bxx))      # sitters look at the court
            yield "furniture/bench", bxx, byy, _z_on(bxx, byy, sf), rot + r.uniform(-4, 4), 1.0
    for s in (0.10, 0.90):
        p = seg.interpolate(s, normalized=True)
        bxx, byy = p.x + nx * 9, p.y + ny * 9
        if ok(bxx, byy):
            yield "furniture/bin_stone", bxx, byy, _z_on(bxx, byy, sf), 0, 1.0

    # ---- fitness corner: four machines on their gravel pad
    fx = [(2001.5, 1150.5), (2006.5, 1150.5), (2001.5, 1160.5), (2006.5, 1160.0)]
    for i, (x, y) in enumerate(fx):
        r = rng(cell, "fit", i)
        if ok(x, y):
            yield "furniture/fitness", x, y, ground(x, y) + .06, r.uniform(0, 360), 1.0

    # ---- benches along the park paths (east half of Madarska gradinka)
    g = sf.get("path_paved")
    if g is not None and not g.is_empty:
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.area < 150 or q.bounds[0] < 2010: continue
            ring = LineString(q.exterior.coords)
            L = ring.length
            s, j = 9.0, 0
            while s < L - 4:
                p = ring.interpolate(s)
                j += 1
                r = rng(cell, "parkb", j)
                if r.random() < .6:
                    for side in (1, -1):
                        t = ring.interpolate(min(L, s + .5)); u = ring.interpolate(max(0, s - .5))
                        ddx, ddy = t.x - u.x, t.y - u.y
                        nn = math.hypot(ddx, ddy) or 1
                        bxx, byy = p.x - ddy / nn * 1.8 * side, p.y + ddx / nn * 1.8 * side
                        if ok(bxx, byy):
                            rot = math.degrees(math.atan2(p.y - byy, p.x - bxx))
                            name = "furniture/bench" if r.random() < .8 else "furniture/bin_steel"
                            yield name, bxx, byy, _z_on(bxx, byy, sf), rot + r.uniform(-5, 5), 1.0
                            break
                s += 17.0

    # ---- one bin by the garage and by the parking
    for (x, y) in ((2106, 1024), (2075, 1007)):
        if ok(x, y):
            yield "furniture/bin_steel", x, y, _z_on(x, y, sf), 0, 1.0