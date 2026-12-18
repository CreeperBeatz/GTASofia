"""Cell c05_02: the tower бл.214А, TC "Витоша" and the service strip on the west edge.

build(): concrete guard booths with barrier arms at the gated car parks,
         worn desire-lines from entrances to the pavement.
place(): bins and a bike rack at the tower and the shopping centre doors.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

GOAL = ("pavement", "path_paved", "path_unpaved", "parking", "grass", "yard", "playground")
HARD = ("building", "carriageway", "tram_bed", "water")


def _paths(cell, m, w=1.5):
    """dirt worn by feet: entrance -> nearest walkable surface, minus roads and buildings"""
    bx = D.cells[cell]["bounds"]
    sf = surfaces(cell)
    gs = [sf[k] for k in GOAL if sf.get(k) is not None and not sf[k].is_empty]
    hs = [sf[k] for k in HARD if sf.get(k) is not None and not sf[k].is_empty]
    if not gs:
        return
    goal, hard = shapely.union_all(gs), shapely.union_all(hs)
    segs = []
    for b in D.buildings:
        if b["cell"] != cell:
            continue
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= len(ring) - 1:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1.5:
                continue
            t = min(max((e.get("at") or L / 2) / L, .06), .94)
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L       # ring is CCW: outside is right
            sx, sy = ex + nx * .45, ey + ny * .45
            q2 = nearest_points(Point(sx, sy), goal)[1]
            if math.dist((sx, sy), (q2.x, q2.y)) > 55:
                continue
            segs.append(LineString([(sx, sy), (q2.x, q2.y)]))
    if not segs:
        return
    g = shapely.union_all([s.buffer(w / 2, cap_style=1) for s in segs])
    g = shapely.difference(g, hard).intersection(shapely.box(*bx))
    if g.is_empty or g.area < 1:
        return
    m.drape("soil", g, 0.02, step=2)


def _booth(m, x, y, z, ang, lod):
    """concrete guard booth + barrier arm across the entrance; +u points away from the road"""
    deg = math.degrees(ang)
    ca, sa = math.cos(ang), math.sin(ang)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    if lod >= 1:
        m.box("flat", (x, y, z + 1.3), (2.4, 2.0, 2.6), rot=deg, color="#aaa69a")
        return
    m.box("concrete", (x, y, z + 1.25), (2.4, 2.0, 2.5), rot=deg, color="#b3aea2")
    m.box("flat", (x, y, z + 2.62), (2.8, 2.4, .22), rot=deg, color="#8a8578")     # roof slab
    wx, wy = P(-1.22, 0)                                                               # window band, road side
    m.quad("glass", (wx, wy + .7, z + 1.9), (wx, wy - .7, z + 1.9), (wx, wy - .7, z + 1.1), (wx, wy + .7, z + 1.1), color="#5a6a72")
    px, py = P(-2.0, 1.5)                                                                # barrier post by the booth
    m.box("metal_dark", (px, py, z + .5), (.24, .24, 1.0), rot=deg, color="#4a4e52")
    ax, ay = P(-2.0, 1.5 + 3.8)                                                          # arm across the drive, at rest
    m.box("metal", ((px + ax) / 2, (py + ay) / 2, z + 1.05), (3.8, .09, .09), rot=deg + 90, color="#c8c0b0")
    m.box("flat", (ax, ay, z + 1.05), (.3, .1, .1), rot=deg + 90, color="#b04434")      # red tip


def _booths(cell, m, lod):
    box = shapely.box(*D.cells[cell]["bounds"]).buffer(1.0)
    lanes = [RO.line(r) for r in RO.drivable() if not r["tunnel"] and not r["bridge"]]
    for a in D.in_cell("areas", cell):
        if a["kind"] != "amenity=parking":
            continue
        tags = a["tags"] or {}
        if tags.get("access") not in ("private", "customers"):
            continue
        g = Polygon(a["ring"])
        if g.area < 500 or not box.intersects(g):
            continue
        best, bq = None, None                                     # nearest road point to the lot
        for L in lanes:
            q = nearest_points(g, L)[1]
            d = g.distance(q)
            if best is None or d < best:
                best, bq = d, q
        if bq is None:
            continue
        cx, cy = g.centroid.x, g.centroid.y
        vx, vy = cx - bq.x, cy - bq.y
        n = math.hypot(vx, vy) or 1.0
        vx, vy = vx / n, vy / n
        x, y = bq.x + vx * 5.0, bq.y + vy * 5.0                   # 5 m inside the lot, by the entrance
        ang = math.atan2(vy, vx)

        def clear(cx_, cy_, a_):                                  # booth and arm out of every lane
            ca, sa = math.cos(a_), math.sin(a_)
            for u, v in ((-1.6, -1.4), (-1.6, 0), (-1.6, 1.4), (0, -1.4), (0, 0), (0, 1.4),
                         (1.6, -1.4), (1.6, 0), (1.6, 1.4), (-2.2, 3.4), (-1.8, 5.6)):
                if RO.in_lane(cx_ + u * ca - v * sa, cy_ + u * sa + v * ca, .2):
                    return False
            return True

        for _ in range(14):                                       # never stand in the lane
            if clear(x, y, ang):
                break
            x, y = x + vx * 1.0, y + vy * 1.0
        if not clear(x, y, ang) or not g.contains(Point(x, y)):
            continue
        _booth(m, x, y, ground(x, y) - .05, ang, lod)


def build(cell, m, lod):
    _booths(cell, m, lod)
    if lod >= 1:
        return
    _paths(cell, m)


# ---------------------------------------------------------------- place()
def place(cell):
    from props.furniture import _Site
    S = _Site(cell)
    r = rng(cell, "detail")
    box = shapely.box(*D.cells[cell]["bounds"])

    def spot(x, y, want):
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            xx, yy = x + dx, y + dy
            if not box.contains(Point(xx, yy)):
                continue
            c = S.cls(xx, yy)
            if c not in want or RO.in_lane(xx, yy, .3):
                continue
            return xx, yy, c
        return None

    def door(bid, out=2.5):
        b = D.by_id.get(bid)
        if b is None:
            return None
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e.get("edge")
            if i is None or i >= len(ring) - 1:
                continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p, q)
            if L < 1.5:
                continue
            t = min(max((e.get("at") or L / 2) / L, .1), .9)
            ex, ey = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            nx, ny = (q[1] - p[1]) / L, -(q[0] - p[0]) / L
            return ex + nx * out, ey + ny * out, math.degrees(math.atan2(-ny, -nx))
        return None

    # tower бл.214А: bike rack + bins at the staircases
    d = door("w166218525")
    if d:
        s = spot(d[0], d[1], ("pavement", "path_paved", "parking", "yard"))
        if s:
            yield "furniture/bike_rack", s[0], s[1], S.z(s[0], s[1], s[2]), d[2] + 90, 1.0
            yield "furniture/bin_steel", s[0] + 1.6, s[1] + .8, S.z(s[0] + 1.6, s[1] + .8, s[2]), r.uniform(0, 360), 1.0
    # TC "Витоша" and the restaurant: a bin each
    for bid in ("w313428712", "w258962741"):
        d = door(bid, 2.2)
        if not d:
            continue
        s = spot(d[0], d[1], ("pavement", "path_paved"))
        if s:
            yield "furniture/bin_steel", s[0], s[1], S.z(s[0], s[1], s[2]), r.uniform(0, 360), 1.0