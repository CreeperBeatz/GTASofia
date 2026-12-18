"""c17_28 — the courtyard of bl. 23 (five staircases facing NW), the 1950s-house yard on
the east, the fast-food terrace "При Слънцето" on the corner, a kids' sandbox in the
court between bl. 23 and the low brick block, and the gravel service yard to the north.

What the generic modules leave empty: the worn dirt strips the residents walk between the
stairwell doors, the crossing paths to the yards, the paved terrace with picnic tables,
the timber sandbox frame, the clothes lines in the house gardens. Nothing stands in a
traffic lane, nothing inside a building, everything sits on ground(x, y).
"""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---------------------------------------------------------------- helpers (copied, standalone)

def _cell_box(cell):
    return box(*D.cells[cell]["bounds"])


def _lane(cell, pad=.3):
    """Traffic lanes + tram beds + building footprints near the cell: places my geometry must not stand in."""
    near = _cell_box(cell).buffer(40)
    parts = []
    for r in R.drivable():
        if r.get("tunnel") or r.get("bridge"):
            continue
        g = R.line(r)
        if g.intersects(near):
            parts.append(g.buffer(r["width"] / 2 + pad, cap_style=2))
    for r in D.in_cell("roads", cell):
        if r["kind"].startswith("rail") and len(r["pts"]) > 1:
            parts.append(R.line(r).buffer(r.get("width", 3) / 2 + pad, cap_style=2))
    hs = [b.poly() for b in D.buildings if b.poly().intersects(near)]
    return shapely.union_all(parts + hs) if parts else None


def _keep(g, avoid):
    if avoid is None:
        return g
    return g.difference(avoid)


def _path(m, cell, avoid, pts, w, dz=.10, mat="soil", color=None):
    # clipped at bounds+1 so nothing crosses the ±2 m rule (buildings may reach into
    # the next cell; their continuation is drawn there)
    g = _keep(LineString(pts).buffer(w / 2, cap_style=2, join_style=2), avoid)
    g = g.intersection(_cell_box(cell).buffer(1.0))
    if g.is_empty:
        return
    for q in (g.geoms if hasattr(g, "geoms") else [g]):
        if q.area > .5:
            m.drape(mat, q, dz, 4.0, color)


def _rect(cx, cy, ang, lx, ly):
    """Axis-independent rectangle: centre, angle (rad), length along +x', width along +y'."""
    ca, sa = math.cos(ang), math.sin(ang)
    return Polygon([(cx + u * ca - v * sa, cy + u * sa + v * ca)
                    for u, v in ((-lx / 2, -ly / 2), (lx / 2, -ly / 2), (lx / 2, ly / 2), (-lx / 2, ly / 2))])


def _dz_on(cell, x, y):
    """Height of the surface a prop stands on (pavement .13, lawn .06, bare dirt .02)."""
    try:
        sf = surfaces(cell)
    except Exception:
        return .06
    p = Point(x, y)
    for k, d in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("steps", .13),
                 ("grass", .06), ("wood", .06), ("pitch", .06), ("playground", .06),
                 ("flowerbed", .06), ("yard", .06), ("bare", .04), ("industrial", .04),
                 ("parking", .0)):
        g = sf.get(k)
        if g is not None and g.contains(p):
            return d
    return .06


def _clothes_line(m, p, q, h=1.7, sag=.22):
    """Two steel poles with one sagging wire between them — the yard dryers of every block."""
    za, zb = ground(*p), ground(*q)
    for (x, y), z in ((p, za), (q, zb)):
        m.tube("metal", [(x, y, z - .05), (x, y, z + h)], .028, sides=5)
    n = 6
    pts = []
    for i in range(n + 1):
        t = i / n
        x = p[0] + (q[0] - p[0]) * t
        y = p[1] + (q[1] - p[1]) * t
        z = za + (zb - za) * t + h - sag * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, .006, sides=4)


# ---------------------------------------------------------------- the cell

def build(cell, m, lod):
    if lod > 0:
        return
    avoid = _lane(cell)
    r = rng(cell, "courtyards")

    # ---- bl. 23: worn strip along the five stairwell doors (they face NW, -0.48/0.88)
    _path(m, cell, avoid, [(1675, 3992), (1690, 4001), (1706, 4009), (1723, 4018), (1735, 4025)], 1.8)
    # branch north into the court between bl. 23 and the brick block
    _path(m, cell, avoid, [(1706, 4009), (1712, 4022), (1715, 4034)], 1.4)
    # on to the houses on the east, then a spur up to the front door of the first
    _path(m, cell, avoid, [(1735, 4025), (1748, 4030), (1762, 4036)], 1.4)
    _path(m, cell, avoid, [(1762, 4036), (1768, 4031), (1772, 4028)], 1.2)

    # ---- "При Слънцето": paved terrace in front of the fast-food door
    # POI at (1613.0, 4028.8), edge normal (-0.874, -0.487); terrace 5.2 m along the front, 3.4 m deep
    ang = math.atan2(-0.873, 0.486)
    terrace = _rect(1611.2, 4027.8, ang, 5.2, 3.4)
    terrace = _keep(terrace, shapely.union_all([b.poly() for b in D.buildings
                                                if b.id != "w166923382" and b.poly().intersects(_cell_box(cell))]))
    m.drape("paving_slab", terrace.intersection(_cell_box(cell).buffer(1.0)), .10, 2.0, color="#a49d90")

    # ---- sandbox in the back court between the street and the brick block:
    # 3.0 m of sand in a timber frame (the court strip is the only open ground here)
    cx, cy = 1712.0, 4036.0
    g = ground(cx, cy)
    sand = _rect(cx, cy, .12, 3.0, 3.0)
    m.drape("sand", sand, .07, 2.0)
    frame = _rect(cx, cy, .12, 3.3, 3.3).difference(_rect(cx, cy, .12, 3.0, 3.0))
    m.prism("wood", list(frame.exterior.coords)[:-1], g - .25, g + .30,
            holes=[list(h.coords)[:-1] for h in frame.interiors], top=True, color="#8a6f4e")
    # a bucket lies by the frame (one low box, cheap)
    bx, by = cx + 2.2, cy - 1.8
    m.prism("plastic", [(bx, by), (bx + .28, by), (bx + .28, by + .24), (bx, by + .24)],
            ground(bx, by) + .02, ground(bx, by) + .26)

    # ---- north: gravel service yard between the garage, the sheds and the small office
    _path(m, cell, avoid, [(1640, 4152), (1658, 4158), (1672, 4164), (1686, 4174), (1693, 4190)], 2.2, mat="gravel")
    _path(m, cell, avoid, [(1658, 4158), (1650, 4153)], 1.4, mat="gravel")
    # worn wheel ruts from the yard towards the gate in the east
    _path(m, cell, avoid, [(1672, 4164), (1680, 4160), (1688, 4158)], 1.6, mat="gravel")

    # ---- one clothes line in the garden between the two 1950s houses (the only
    # span here clear of the road and the walls; the courts belong to the street)
    _clothes_line(m, (1786, 4038), (1792, 4035), h=1.5 + .15 * r.random())


def place(cell):
    avoid = _lane(cell, pad=.4)
    blds = shapely.union_all([b.poly().buffer(.3) for b in D.buildings
                              if b.poly().intersects(_cell_box(cell).buffer(30))])
    shapely.prepare(avoid)
    shapely.prepare(blds)

    def ok(x, y):
        p = Point(x, y)
        return not (avoid.contains(p) or blds.contains(p))

    # name, x, y, extra height above the local surface, rotation
    items = [
        # bench in the back court, looking at the sandbox
        ("furniture/bench_iron", 1708, 4034, .0, 26),
        # bench in the house garden
        ("furniture/bench", 1783, 4044, .0, 205),
        # bins: one by the service yard, one by the garages
        ("furniture/bin_steel", 1688, 4180, .0, 0),
        ("furniture/bin_steel", 1664, 4152, .0, 0),
        # postbox at the house end of the door path
        ("furniture/postbox", 1765, 4036, .0, 300),
        # two picnic tables stand on the fast-food terrace (its drape is .10 high)
        ("furniture/picnic_table", 1610.0, 4027.0, .05, 30),
        ("furniture/picnic_table", 1612.4, 4028.6, .05, 30),
    ]
    for name, x, y, zoff, rot in items:
        if not ok(x, y):
            continue
        yield name, x, y, ground(x, y) + _dz_on(cell, x, y) + zoff, rot, 1.0