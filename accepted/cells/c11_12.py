"""c11_12 (Lagera east): the court's little park, courtyard life between the 4-floor brick rows,
worn paths, fenced kitchen gardens, a clothes line, the boules court kerb,
playground equipment at the two mapped playground nodes."""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from ks import D, ground, rng, cell_box
from ks import roads as R

CLOTH = ("#b9c4c9", "#c9c2b4", "#8fa0ad", "#c4a99a", "#a8b09a")
SOIL = "#8a7a63"
LEAF = ("#5f7a4a", "#6d8654", "#556e42", "#7a8a52")
PAVE_DZ = 0.13


def _guards(cell):
    bx = cell_box(cell).buffer(30)
    lane = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                              for r in R.drivable() if not r["tunnel"] and not r["bridge"]
                              and R.line(r).intersects(bx)] or [shapely.Point(1e7, 1e7)])
    hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                            if b.poly().intersects(bx)] or [shapely.Point(1e7, 1e7)])
    shapely.prepare(lane)
    shapely.prepare(hs)
    return lane, hs


def _ok(lane, hs, x, y, rad=0.6, cell=None):
    if cell is not None:
        x0, y0, x1, y1 = cell_box(cell).bounds
        if not (x0 + rad < x < x1 - rad and y0 + rad < y < y1 - rad):
            return False
    p = Point(x, y).buffer(rad)
    return not lane.intersects(p) and not hs.intersects(p)


def _disc(cx, cy, r, n=18):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _bed(m, lane, hs, cell, x, y, r, rng_):
    if not _ok(lane, hs, x, y, r + .3, cell):
        return
    m.polygon("soil", _disc(x, y, r), z=lambda xs, ys: ground(xs, ys) + .12, color=SOIL)
    for i in range(6):
        a = 2 * math.pi * i / 6 + rng_.uniform(-.3, .3)
        rr = r * .55
        bx, by = x + rr * math.cos(a), y + rr * math.sin(a)
        m.box("grass", (bx, by, float(ground(bx, by)) + .32), (.72, .72, .60),
              rot=rng_.uniform(0, 90), color=rng_.choice(LEAF))


def _path(m, pts, width, dz=.03):
    m.drape("soil", LineString(pts).buffer(width / 2, cap_style=2), dz, step=3.0)


def _line(m, lane, hs, cell, x, y, ang, ln, rng_):
    if not all(_ok(lane, hs, x + math.cos(math.radians(ang)) * ln / 2 * s,
                   y + math.sin(math.radians(ang)) * ln / 2 * s, .5, cell) for s in (-1, 0, 1)):
        return
    if not _ok(lane, hs, x, y, .5, cell):
        return
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    g = float(ground(x, y))
    for s in (-1, 1):
        px, py = x + ca * ln / 2 * s, y + sa * ln / 2 * s
        m.tube("metal_dark", [(px, py, g - .05), (px, py, g + 2.1)], .035, sides=6, color="#3c3f43")
    for h in (1.95, 1.62):
        m.tube("metal_dark", [(x - ca * ln / 2, y - sa * ln / 2, g + h),
                              (x + ca * ln / 2, y + sa * ln / 2, g + h)], .010, sides=4, color="#4a4d50")
    for i in range(3):
        t = (-.62, .0, .62)[i]
        m.box("fabric", (x + ca * t, y + sa * t, g + 1.55), (.75, .03, .78),
              rot=math.degrees(math.atan2(sa, ca)) + rng_.uniform(-6, 6), color=rng_.choice(CLOTH))


def _garden(m, lane, hs, cell, x, y, w, h, ang, rng_):
    """Kitchen garden: low wire fence on posts, soil inside, a couple of rows."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    if not _ok(lane, hs, x, y, max(w, h) / 2 + .4, cell):
        return
    corners = []
    for (u, v) in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        corners.append((x + ca * u - sa * v, y + sa * u + ca * v))
    g = float(ground(x, y))
    m.polygon("soil", corners, z=lambda xs, ys: ground(xs, ys) + .10, color="#8a7a63")
    n = max(2, round(w / 2.0))
    posts = [corners[0], corners[1], corners[2], corners[3]]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        for k in range(n if i % 2 == 0 else max(1, round(h / 2.0))):
            t = k / max(1, (n if i % 2 == 0 else max(1, round(h / 2.0))))
            px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            m.tube("metal_dark", [(px, py, g - .05), (px, py, g + .95)], .025, sides=5, color="#3c3f43")
        for hz in (.55, .90):
            m.tube("metal_dark", [(p[0], p[1], g + hz), (q[0], q[1], g + hz)], .006, sides=4, color="#4a4d50")
    for i in range(3):   # rows of vegetables
        t = -h / 2 + (i + .5) * h / 3
        rx, ry = x + ca * 0 - sa * t, y + sa * 0 + ca * t
        m.box("grass", (rx, ry, g + .20), (w * .7, .45, .24), rot=math.degrees(math.atan2(sa, ca)),
              color=rng_.choice(("#6d8654", "#7a8a52", "#83935c")))


def build(cell, m, lod):
    lane, hs = _guards(cell)
    r = rng(cell, "details")
    if lod >= 1:
        m.polygon("paving_slab", _disc(535, 890, 4.5, 14),
                  z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c9c5bb")
        _path(m, [(510, 912), (501, 924)], 1.6)
        return
    # ---- the court's park: paved ring around a round flower bed, with a low kerb
    if _ok(lane, hs, 535, 890, 5.0, cell):
        m.polygon("paving_slab", _disc(535, 890, 4.5), holes=[_disc(535, 890, 2.6, 14)],
                  z=lambda xs, ys: ground(xs, ys) + PAVE_DZ, color="#c9c5bb")
        gz = float(ground(535, 890))
        m.prism("kerb", _disc(535, 890, 4.62, 14), gz - .05, gz + .16,
                holes=[list(Polygon(_disc(535, 890, 4.44)).exterior.coords)])
        _bed(m, lane, hs, cell, 535, 890, 2.4, r)
    # ---- worn paths in the courtyards between the brick rows
    _path(m, [(510, 912), (501, 924)], 1.6)
    _path(m, [(489, 942), (478, 952), (468, 962)], 1.5)
    _path(m, [(465, 977), (455, 986), (450, 994)], 1.4)
    # ---- fenced kitchen gardens in the courtyard of бл. 28/29
    _garden(m, lane, hs, cell, 476, 946, 6.0, 3.6, 20, r)
    _garden(m, lane, hs, cell, 492, 962, 5.0, 3.2, 20, r)
    _garden(m, lane, hs, cell, 462, 968, 5.5, 3.4, -35, r)
    _line(m, lane, hs, cell, 502, 950, 20, 8.0, r)
    # ---- boules court: low concrete kerb around the mapped gravel court
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=pitch" and a.get("tags", {}).get("sport") == "boules":
            ring = [tuple(p) for p in a["ring"]]
            poly = Polygon(ring)
            if poly.is_empty or poly.area < 20:
                continue
            cx, cy = poly.centroid.x, poly.centroid.y
            gz = float(ground(cx, cy))
            m.prism("kerb", ring, gz - .05, gz + .12, holes=[list(poly.buffer(-.18).exterior.coords)])
    # (the court clock stands on an arm of the building that lies in c11_11: see there)


def place(cell):
    r = rng(cell, "play")
    for p in D.points.get("playground", []):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        x0, y0, x1, y1 = cell_box(cell).bounds
        if not (x0 + 3 < x < x1 - 3 and y0 + 3 < y < y1 - 3):
            continue
        ang = r.uniform(0, 180)
        z = float(ground(x, y)) + .06
        yield "furniture/swing", x - 2.0, y, z, ang, 1.0
        yield "furniture/slide", x + 2.0, y + .5, z, ang + 180, 1.0
        if r.random() < .8:
            yield "furniture/climbing_frame", x, y + 3.0, z, ang, 1.0
    # two benches at the boules court
    for a in D.in_cell("areas", cell):
        if a["kind"] == "leisure=pitch" and a.get("tags", {}).get("sport") == "boules":
            poly = Polygon(a["ring"])
            cx, cy = poly.centroid.x, poly.centroid.y
            edge = poly.exterior.interpolate(poly.length * .25)
            bx, by = edge.x, edge.y
            if not _ok(*_guards(cell), bx, by, .8):
                continue
            yield "furniture/bench", bx, by, float(ground(bx, by)) + .06, \
                math.degrees(math.atan2(cy - by, cx - bx)), 1.0
            break