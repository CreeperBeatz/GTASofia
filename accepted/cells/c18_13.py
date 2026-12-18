"""c18_13 details: the courtyards between the co-op rows, the garden at Tsar Peter street,
the kindergarten yard and the pool "Madara" grounds.
Gravel paths laid through every big yard (the OSM data has none), benches and bins where a
courtyard meets the pavement, benches along the west arm of Madarska gradinka."""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces, cell_box, roads

GRAVEL_Z = 0.09          # yard is draped at 0.06: the path sits 3 cm above it
PATH_W = 2.6             # width of a courtyard footpath
SKIP = ("building", "carriageway", "pavement", "path_paved", "playground", "steps", "tram_bed", "parking", "cycleway")
RAISE = ("pavement", "path_paved", "cycleway", "steps")


def _courtyard_path(m, yard, r):
    """One gravel footpath through a yard, along its long axis, clear of everything paved."""
    poly = yard
    mrr = poly.minimum_rotated_rectangle
    co = list(mrr.exterior.coords)
    # longest side of the MRR = the axis of the courtyard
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


def build(cell, m, lod):
    if lod: return                                    # far view: the terrain tint says courtyard enough
    sf = surfaces(cell)
    clear = None
    for k in SKIP:
        g = sf.get(k)
        if g is not None and not g.is_empty:
            clear = g if clear is None else clear.union(g)
    yards = sf.get("yard")
    if yards is None or yards.is_empty: return
    parts = yards.geoms if hasattr(yards, "geoms") else [yards]
    for i, y in enumerate(sorted(parts, key=lambda g: -g.area)):
        if y.area < 220: continue
        r = rng(cell, "court", i)
        _courtyard_path(m, y, r)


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
    def ok(x, y):
        if not cell_box(cell).contains(Point(x, y)): return False
        if roads.in_lane(x, y, .3): return False
        for k in ("building", "carriageway", "playground", "steps", "tram_bed", "water"):
            g = sf.get(k)
            if g is not None and not g.is_empty and g.contains(Point(x, y)): return False
        return True

    # ---- benches and bins in the big courtyards, near where the yard meets a pavement
    yards = sf.get("yard")
    parts = sorted((yards.geoms if hasattr(yards, "geoms") else [yards]), key=lambda g: -g.area) if yards is not None and not yards.is_empty else []
    for i, y in enumerate(parts):
        if y.area < 300: continue
        r = rng(cell, "courtprop", i)
        pav = sf.get("path_paved")
        if pav is None or pav.is_empty: continue
        q = shapely.ops.nearest_points(Point(y.representative_point()), pav)[1]
        # stand where the yard touches the pavement, turned into the yard
        vx, vy = q.x - y.representative_point().x, q.y - y.representative_point().y
        n = math.hypot(vx, vy) or 1
        bx, by = q.x - vx / n * 2.2, q.y - vy / n * 2.2
        if not ok(bx, by): continue
        rot = math.degrees(math.atan2(q.y - by, q.x - bx))
        yield "furniture/bench", bx, by, _z_on(bx, by, sf), rot + r.uniform(-6, 6), 1.0
        tx, ty = bx + r.uniform(-3, 3), by + r.uniform(-2, 2)
        if ok(tx, ty) and math.dist((tx, ty), (bx, by)) > 1.6:
            yield "furniture/bin_steel", tx, ty, _z_on(tx, ty, sf), r.uniform(0, 360), 1.0

    # ---- the garden at 1838,1044: two benches and a bin under the trees
    for (gx, gy, rot) in ((1830, 1035, 20), (1846, 1052, 200), (1838, 1043, 110)):
        if ok(gx, gy):
            yield "furniture/bench" if rot != 110 else "furniture/bin_steel", gx, gy, _z_on(gx, gy, sf), rot, 1.0

    # ---- benches along the west arm of Madarska gradinka (path_paved 1935..2000, 1116..1200)
    g = sf.get("path_paved")
    if g is not None and not g.is_empty:
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.area < 100 or q.bounds[0] > 1990: continue
            ring = LineString(q.exterior.coords)
            L = ring.length
            s = 8.0
            j = 0
            while s < L - 4:
                p = ring.interpolate(s)
                j += 1
                r = rng(cell, "parkb", j)
                if r.random() < .55:
                    for side in (1, -1):
                        t = ring.interpolate(min(L, s + .5))
                        u = ring.interpolate(max(0, s - .5))
                        dx, dy = t.x - u.x, t.y - u.y
                        n = math.hypot(dx, dy) or 1
                        bx, by = p.x - dy / n * 1.7 * side, p.y + dx / n * 1.7 * side
                        if ok(bx, by):
                            rot = math.degrees(math.atan2(p.y - by, p.x - bx))
                            name = "furniture/bench" if r.random() < .8 else "furniture/bin_steel"
                            yield name, bx, by, _z_on(bx, by, sf), rot + r.uniform(-5, 5), 1.0
                            break
                s += 16.0