"""c34_-8: the courtyards of the Димитър Стефанов 11 estate (blocks А-Ж) and the
Джидров row: worn dirt paths from every entrance to the service road, the playground
between Д and Ж, benches and bins where people wait, bollards at the foot of the paths.

Everything is placed from the real surfaces: paths only on yard/grass that touches
nothing in traffic, props only on free ground, heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_PAVE = ("pavement", "path_paved", "path_unpaved", "parking", "industrial", "markings")
_PLAY = None


def _polys(g):
    if g is None or g.is_empty:
        return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


def _site(cell):
    """surfaces + the polygon worn paths may run on (yard/grass/bare minus roads and buildings)."""
    sf = surfaces(cell)

    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    free = U(("yard", "grass", "bare", "wood", "playground")).difference(U(_BLOCK + _PAVE)).intersection(cell_box(cell))
    shapely.prepare(free)
    return sf, free


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and shapely.covers(g, p):
            return k
    return None


def _ok(free, x0, y0, x1, y1, step=.6):
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, math.ceil(L / step))
    return all(free.contains(Point(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)) for i in range(n + 1))


def _trim(free, x0, y0, x1, y1):
    """the segment if it stays on free ground, else a shorter centred piece, else None"""
    if _ok(free, x0, y0, x1, y1):
        return (x0, y0, x1, y1)
    for k in (.75, .5, .3):
        t0, t1 = (1 - k) / 2, (1 + k) / 2
        if _ok(free, x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1):
            return (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
    return None


# cool tints that pull the rust out of the soil texture, as the ground module uses them
_SOIL_TINT = ("#acc4d8", "#a0b8cc", "#94aac0")


def _path(m, free, pts, width=1.6, mat="gravel", dz=.10, color=None):
    """a worn path: one gravel ribbon draped on the terrain, clipped to free ground"""
    line = LineString(pts).buffer(width / 2, cap_style=2)
    line = line.intersection(free)
    if line.is_empty or line.area < 1.0:
        return
    m.drape(mat, line, dz, 2.0, color)


def _service_pts(cell):
    """all service-road centre points, for finding where each entrance meets a road"""
    pts = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("service", "footway", "steps"):
            pts.extend(r["pts"])
    return pts


def _nearest(pts, x, y):
    best, bd = None, 1e18
    for p in pts:
        d = (p[0] - x) ** 2 + (p[1] - y) ** 2
        if d < bd:
            best, bd = p, d
    return best


def build(cell, m, lod):
    global _PLAY
    if lod > 0:
        return
    sf, free = _site(cell)
    road_pts = _service_pts(cell)

    # ---- worn paths: from every apartment block towards the nearest service road
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartments", "residential", "yes") or (b.get("levels") or 0) < 2:
            continue
        cx, cy = b["centre"]
        t = _nearest(road_pts, cx, cy)
        if t is None:
            continue
        # start at the building outline on the side of the road, end 1 m short of the road centre
        poly = b.poly()
        q = poly.exterior.interpolate(poly.exterior.project(Point(t)))
        dx, dy = t[0] - q.x, t[1] - q.y
        L = math.hypot(dx, dy)
        if L < 3:
            continue
        ex, ey = t[0] - dx / L * 1.2, t[1] - dy / L * 1.2
        s = _trim(free, q.x, q.y, ex, ey)
        if s:
            r = rng(b["id"], "path")
            mat = r.choice(("gravel", "gravel", "soil"))
            _path(m, free, [(s[0], s[1]), ((s[0] + s[2]) / 2 + r.uniform(-.8, .8), (s[1] + s[3]) / 2 + r.uniform(-.8, .8)), (s[2], s[3])],
                  width=r.uniform(1.3, 1.9), mat=mat, color=_SOIL_TINT[r.randrange(len(_SOIL_TINT))] if mat == "soil" else None)

    # ---- spur to the playground between the blocks, and a bench + bin beside it
    play = [a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=playground"]
    if play:
        ring = play[0]["ring"]
        px, py = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
        t = _nearest(road_pts, px, py)
        s = _trim(free, px, py, t[0], t[1])
        if s:
            # stop at the sand: a worn path must not lie across the playground
            _path(m, free.difference(shapely.Polygon(ring)), [(s[0], s[1]), (s[2], s[3])], width=1.6, mat="gravel")
        _PLAY = (px, py)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "props")
    z = lambda x, y: ground(x, y) + (.13 if _cls(sf, x, y) in ("pavement", "path_paved") else .06)

    # ---- playground equipment on the mapped playground
    play = [a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=playground"]
    if play:
        ring = play[0]["ring"]
        px, py = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
        a = math.radians(20)
        for name, ox, oy, rot in (("furniture/swing", -4.0, 1.5, 20), ("furniture/slide", 2.0, -1.0, 200),
                                  ("furniture/climbing_frame", 5.0, 3.5, 90), ("furniture/bench_iron", -1.0, -4.5, 160)):
            x, y = px + ox * math.cos(a) - oy * math.sin(a), py + ox * math.sin(a) + oy * math.cos(a)
            if free.contains(Point(x, y)):
                yield name, x, y, z(x, y), rot, 1.0
        if free.contains(Point(px + 1.0, py - 5.0)):
            yield "furniture/bin_steel", px + 1.0, py - 5.0, z(px + 1.0, py - 5.0), 0, 1.0

    # ---- benches and bins at the ends of the worn paths, under the trees
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartments",) or (b.get("levels") or 0) < 4:
            continue
        if rng(b["id"], "seat").random() < .55:
            continue
        cx, cy = b["centre"]
        t = _nearest(_service_pts(cell), cx, cy)
        if t is None:
            continue
        dx, dy = t[0] - cx, t[1] - cy
        L = math.hypot(dx, dy)
        x, y = cx + dx / L * min(L - 2.5, 6.0), cy + dy / L * min(L - 2.5, 6.0)
        if not free.contains(Point(x, y)):
            continue
        rot = math.degrees(math.atan2(-dy, -dx)) + r.uniform(-15, 15)
        yield "furniture/bench_iron", x, y, z(x, y), rot, r.uniform(.92, 1.05)
        if r.random() < .5 and free.contains(Point(x - 1.2, y + .8)):
            yield "furniture/bin_steel", x - 1.2, y + .8, z(x - 1.2, y + .8), r.uniform(0, 360), 1.0