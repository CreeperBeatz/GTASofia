"""c34_-7: the yard between the Проф. Петър Джидров row, the 8-ми декември offices and
the car parks: worn paths from each entrance to the service road, the playground
between В and Г, bollards where cars enter the parking, benches by the play area.

Everything is placed from the real surfaces: paths only on yard/grass that stays
clear of traffic, props only on free ground, heights from ground(x, y).
"""
import math
import shapely
from shapely.geometry import Point, LineString
from ks import D, ground, rng, surfaces, cell_box

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_PAVE = ("pavement", "path_paved", "path_unpaved", "parking", "industrial", "markings")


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


def _road_pts(cell):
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
    if lod > 0:
        return
    sf, free = _site(cell)
    road_pts = _road_pts(cell)

    # ---- worn paths: from every apartment block towards the nearest service road
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartments", "residential", "yes") or (b.get("levels") or 0) < 2:
            continue
        cx, cy = b["centre"]
        t = _nearest(road_pts, cx, cy)
        if t is None:
            continue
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

    # ---- spur to the playground between the blocks
    play = [a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=playground"]
    if play:
        ring = play[0]["ring"]
        px, py = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
        t = _nearest(road_pts, px, py)
        s = _trim(free, px, py, t[0], t[1])
        if s:
            # stop at the sand: a worn path must not lie across the playground
            _path(m, free.difference(shapely.Polygon(ring)), [(s[0], s[1]), (s[2], s[3])], width=1.6, mat="gravel")

    # ---- asphalt pads under the two carports: the shared canopy pad is draped at
    #      dz .05 and sinks under the grass surface (.06), leaving the canopy on lawn
    paved = shapely.union_all([sf[k] for k in ("parking", "carriageway", "pavement", "path_paved", "path_unpaved", "industrial")
                               if sf.get(k) is not None and not sf[k].is_empty])
    for bid in ("w1374164708", "w1374164709"):
        b = D.by_id.get(bid)
        if not b:
            continue
        pad = b.poly().buffer(.8).difference(paved)
        if not pad.is_empty and pad.area > 1.0:
            m.drape("asphalt", pad, .09, 4.0)


def place(cell):
    sf, free = _site(cell)
    r = rng(cell, "props")
    z = lambda x, y: ground(x, y) + (.13 if _cls(sf, x, y) in ("pavement", "path_paved") else .06)

    # ---- playground equipment on the mapped playground
    play = [a for a in D.in_cell("areas", cell) if a.get("kind") == "leisure=playground"]
    if play:
        ring = play[0]["ring"]
        px, py = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
        for name, ox, oy, rot in (("furniture/swing", -3.5, 2.0, 30), ("furniture/slide", 2.5, -1.5, 150),
                                  ("furniture/climbing_frame", 4.5, 4.0, 90), ("furniture/bench_iron", -1.5, -4.5, 160),
                                  ("furniture/bench_iron", 1.5, 6.0, 340)):
            x, y = px + ox, py + oy
            if free.contains(Point(x, y)):
                yield name, x, y, z(x, y), rot, 1.0
        if free.contains(Point(px + .5, py - 5.5)):
            yield "furniture/bin_steel", px + .5, py - 5.5, z(px + .5, py - 5.5), 0, 1.0

    # ---- bollards where cars enter the mapped car parks (flanking the entrance, off the lane)
    from ks import roads as R
    for p in D.points.get("parking_entrance", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        # perpendicular to the nearest road so the pair flanks the opening, not the traffic
        best, bd = None, 1e18
        for rr in D.in_cell("roads", cell):
            if rr["kind"] != "service":
                continue
            for a, b in zip(rr["pts"], rr["pts"][1:]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                L2 = dx * dx + dy * dy or 1
                t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / L2))
                qx, qy = a[0] + dx * t, a[1] + dy * t
                d = (qx - x) ** 2 + (qy - y) ** 2
                if d < bd:
                    best, bd, bw = (dx, dy), d, rr.get("width") or 4.0
        if best is None:
            continue
        L = math.hypot(*best)
        nx, ny = -best[1] / L, best[0] / L
        off = bw / 2 + .6
        for s in (-1, 1):
            bx, by = x + s * nx * off, y + s * ny * off
            if R.in_lane(bx, by, .3):
                continue
            yield "furniture/bollard", bx, by, z(bx, by), 0, 1.0

    # ---- benches and bins at the ends of the worn paths
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("apartments",) or (b.get("levels") or 0) < 4:
            continue
        if rng(b["id"], "seat").random() < .55:
            continue
        cx, cy = b["centre"]
        t = _nearest(_road_pts(cell), cx, cy)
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