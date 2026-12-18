"""Cell c05_03: Пазар Борово and the shops along Тодор Каблешков.

build(): the market stalls of Пазар Борово (posts, table, fabric canopy, crates),
         worn desire-lines from entrances to the pavement.
place(): benches and bins around the marketplace and the Борово Център door.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RO

GOAL = ("pavement", "path_paved", "path_unpaved", "parking", "grass", "yard", "playground")
HARD = ("building", "carriageway", "tram_bed", "water")
FABRIC = ["#9c5244", "#5a6f8a", "#77855c", "#b3a98f", "#8a5a6a", "#a8794e"]
WOOD = "#7a5c38"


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


def _stall(m, x, y, z, ang, w, d, h, fabric, r, lod):
    """one market stall: 4 posts, a table with crates, gabled fabric canopy"""
    ca, sa = math.cos(ang), math.sin(ang)
    deg = math.degrees(ang)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    if lod >= 1:
        m.box("flat", (x, y, z + 1.3), (w, d, 2.6), rot=deg, color=fabric)
        return
    for u in (-w / 2 + .12, w / 2 - .12):
        for v in (-d / 2 + .12, d / 2 - .12):
            px, py = P(u, v)
            m.box("wood", (px, py, z + h / 2), (.07, .07, h), rot=deg, color=WOOD)
    m.box("wood", (x, y, z + .84), (w - .5, d - .7, .05), rot=deg, color="#8a6a42")   # table top
    for u in (-w / 2 + .6, w / 2 - .6):                                                  # plank legs
        px, py = P(u, 0)
        m.box("wood", (px, py, z + .42), (.08, d - .9, .84), rot=deg, color=WOOD)
    for _ in range(r.randint(1, 3)):                                    # crates
        u = r.uniform(-w / 2 + .8, w / 2 - .8)
        v = r.uniform(-d / 2 + .6, d / 2 - .6)
        px, py = P(u, v)
        m.box("wood", (px, py, z + .98), (.42, .32, .24), rot=deg + r.uniform(-14, 14),
              color=r.choice(["#8a6a42", "#6f7a52", "#9c5244"]))
    zc, zr = z + h, z + h + .38                      # eaves and ridge heights
    a1 = P(-w / 2 - .2, -d / 2 - .25); a2 = P(w / 2 + .2, -d / 2 - .25)
    a3 = P(w / 2 + .2, d / 2 + .25); a4 = P(-w / 2 - .2, d / 2 + .25)
    r1 = P(-w / 2 - .2, 0); r2 = P(w / 2 + .2, 0)
    m.quad("fabric", (*a1, zc), (*a2, zc), (*r2, zr), (*r1, zr), color=fabric)   # front slope
    m.quad("fabric", (*r1, zr), (*r2, zr), (*a3, zc), (*a4, zc), color=fabric)   # back slope
    m.quad("fabric", (*a1, zc), (*a1, zc - .32), (*a2, zc - .32), (*a2, zc), color=fabric)   # skirts
    m.quad("fabric", (*a3, zc), (*a3, zc - .32), (*a4, zc - .32), (*a4, zc), color=fabric)


def _market(cell, m, lod):
    """rows of stalls across the square, aisles between them, like Пазар Борово"""
    a = next((a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=marketplace"), None)
    if a is None:
        return
    g = Polygon(a["ring"])
    houses = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b["cell"] == cell])
    shapely.prepare(houses)
    rect = shapely.minimum_rotated_rectangle(g)
    pts = np.array(list(rect.exterior.coords)[:4])
    e01, e12 = pts[1] - pts[0], pts[2] - pts[1]
    l01, l12 = np.linalg.norm(e01), np.linalg.norm(e12)
    if l01 >= l12:
        o, U, Lu, V, Lv = pts[0], e01 / l01, l01, e12 / l12, l12
    else:
        o, U, Lu, V, Lv = pts[1], e12 / l12, l12, e01 / l01, l01
    if np.dot(V, (g.centroid.x, g.centroid.y) - o) < 0:
        V = -V                                          # V points into the square
    r = rng(cell, "market")
    for k, v in enumerate(np.arange(6.5, Lv - 5.5, 9.5)):
        face = V if k % 2 == 0 else -V                  # front of the stall faces the aisle
        ang = math.atan2(face[1], face[0])
        ca, sa = math.cos(ang), math.sin(ang)
        for s in np.arange(4.0, Lu - 3.0, 4.9):
            px, py = o[0] + U[0] * s + V[0] * v, o[1] + U[1] * s + V[1] * v
            if not g.contains(Point(px, py)):
                continue
            w = r.uniform(2.7, 3.3)
            foot = shapely.affinity.affine_transform(
                shapely.box(px - (w / 2 + .2), py - 1.4, px + (w / 2 + .2), py + 1.4),
                [ca, -sa, sa, ca, px - ca * px + sa * py, py - sa * px - ca * py])
            bad = houses.intersects(foot) or RO.in_lane(px, py, .3) or any(
                RO.in_lane(*c, .3) for c in foot.exterior.coords)
            if bad:
                continue
            if r.random() < .18:                        # gaps: not every bay is rented
                continue
            _stall(m, px, py, ground(px, py), ang, w, 2.3, r.uniform(2.2, 2.5),
                   r.choice(FABRIC), r, lod)


def build(cell, m, lod):
    if lod >= 1:
        _market(cell, m, lod)                        # plain boxes only
        return
    _market(cell, m, lod)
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

    # ---- benches and bins around the marketplace edge, looking at the stalls
    a = next((a for a in D.in_cell("areas", cell) if a["kind"] == "amenity=marketplace"), None)
    if a is not None:
        g = Polygon(a["ring"])
        cx, cy = g.centroid.x, g.centroid.y
        for f in (.05, .18, .31, .44, .57, .7, .83, .93):
            px, py = g.exterior.interpolate(f, normalized=True).coords[0]
            tx, ty = cx + (px - cx) * .9, cy + (py - cy) * .9
            s = spot(tx, ty, ("pavement", "path_paved", "yard", "grass"))
            if not s:
                continue
            xx, yy, c = s
            rot = math.degrees(math.atan2(cy - yy, cx - xx))
            if r.random() < .6:
                yield "furniture/bench_iron", xx, yy, S.z(xx, yy, c), rot + r.uniform(-6, 6), .95 + .1 * r.random()
            else:
                yield "furniture/bin_steel", xx + 1.2, yy, S.z(xx + 1.2, yy, c), rot, 1.0

    # ---- Борово Център door: bike rack + bin; the Lidl door: a bin
    for bid, kinds in (("w313097283", ("bike_rack", "bin_steel")), ("w589854027", ("bin_steel",))):
        b = D.by_id.get(bid)
        if b is None:
            continue
        ring = b["ring"]
        done = set()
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
            for kind in kinds:
                if kind in done:
                    continue
                s = spot(ex + nx * 2.5, ey + ny * 2.5, ("pavement", "path_paved", "parking"))
                if s:
                    done.add(kind)
                    yield "furniture/" + kind, s[0], s[1], S.z(s[0], s[1], s[2]), \
                          math.degrees(math.atan2(-ny, -nx)) + (90 if kind == "bike_rack" else 0), 1.0