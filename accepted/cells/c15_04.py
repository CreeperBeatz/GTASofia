"""Cell c15_04 (Lozenets Southwest 2): the courtyard of the Бс-2-64 slab (bl.8,
бул. Петко Ю. Тодоров 8 / Орехова гора) gets its six worn paved stair strips and
the dirt connector between them, exactly where the six staircase doors are mapped
(edges 3 and 5).  Nothing new goes into a traffic lane or into a footprint."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import ground, rng, surfaces, cell_box
from ks import roads

PAVE_Z = 0.13        # paving strip, same as ground/paths pavement
DIRT_Z = 0.08        # worn dirt connector: above the yard patches, below the pavement
STRIP_W = 2.2        # width of a stair strip
CONN_W = 1.8         # width of the dirt connector
STRIP_L = 6.0        # how far a strip runs out from the door

# the six staircase doors of w166219262 (from b["entrances"]) with the outward wall normal
STAIRS = [
    ((1239.2, -725.9), (-0.989, 0.148)),
    ((1241.6, -709.9), (-0.989, 0.148)),
    ((1244.0, -693.7), (-0.989, 0.148)),
    ((1247.7, -678.3), (-0.989, 0.148)),
    ((1250.1, -662.6), (-0.989, 0.148)),
    ((1252.5, -646.2), (-0.989, 0.148)),
]

PAVE_TINT = "#c9c5bb"
DIRT_TINT = "#c3b9a3"
PATCH_DARK = ("#b2aea4", "#a8a49a", "#9d998f")
PATCH_LIGHT = ("#d6d2c8", "#dedad0")

# props: (module/name, x, y, rot) - stairs 1..6, checked against surfaces and lanes
PROPS = [
    ("furniture/bike_rack", 1242.0, -693.4, 250),
    ("furniture/bin_steel", 1239.6, -709.6, 20),
    ("furniture/bin_steel", 1245.7, -678.0, 200),
    ("furniture/info_board", 1248.1, -662.3, 250),
    ("furniture/bike_rack", 1250.5, -645.9, 250),
]


def _strip(door, n):
    """Oriented box from the door outwards along the wall normal."""
    nx, ny = n
    px, py = -ny, nx                       # along the wall
    a = (door[0] + nx * 0.4, door[1] + ny * 0.4)
    b = (door[0] + nx * STRIP_L, door[1] + ny * STRIP_L)
    hw = STRIP_W / 2
    return Polygon([(a[0] - px * hw, a[1] - py * hw), (b[0] - px * hw, b[1] - py * hw),
                    (b[0] + px * hw, b[1] + py * hw), (a[0] + px * hw, a[1] + py * hw)])


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "court")
    box = cell_box(cell)
    sf = surfaces(cell)
    covered = shapely.union_all([sf[k] for k in ("building", "carriageway", "pavement", "path_paved",
                                                 "path_unpaved", "parking", "playground", "steps")
                                 if k in sf])
    free = box.difference(covered)
    step = 4 if lod == 0 else 16
    fine = lod == 0
    # the six worn paving strips at the staircase doors
    for door, n in STAIRS:
        g = _strip(door, n).intersection(free)
        if g.is_empty or g.area < 1.0:
            continue
        m.drape("paving_slab", g, PAVE_Z, step, PAVE_TINT)
        if fine:
            for _ in range(2):
                p = g.representative_point()
                cx, cy = p.x + r.uniform(-1, 1), p.y + r.uniform(-1, 1)
                s = r.uniform(0.4, 0.9)
                q = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                if not q.is_empty and q.area > 0.3:
                    m.drape("paving_slab", q, PAVE_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))
    # dirt connector through the outer ends of the strips
    pts = [(d[0] + n[0] * (STRIP_L - 0.4), d[1] + n[1] * (STRIP_L - 0.4)) for d, n in STAIRS]
    line = LineString(pts)
    g = line.buffer(CONN_W / 2, cap_style=1, join_style=1).intersection(free)
    if not g.is_empty and g.area > 2:
        m.drape("gravel", g, DIRT_Z, step, DIRT_TINT)
        if fine:
            for _ in range(max(2, int(line.length / 12))):
                p = line.interpolate(r.random() * line.length)
                s = r.uniform(0.8, 1.8)
                q = shapely.box(p.x - s, p.y - s * 0.6, p.x + s, p.y + s * 0.6).intersection(g)
                if not q.is_empty and q.area > 0.4:
                    m.drape("gravel", q, DIRT_Z + 0.02, 2, r.choice(PATCH_DARK + PATCH_LIGHT))


def _z(cell_sf, x, y):
    """Prop base height: pavement gets +0.13, everything else the bare ground."""
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        if k in cell_sf and cell_sf[k].contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y)


def place(cell):
    sf = surfaces(cell)
    for name, x, y, rot in PROPS:
        if roads.in_lane(x, y):
            p = roads.push_out(x, y, 0.6)
            if p is None:
                continue
            x, y = p
        if any(k in sf and sf[k].contains(Point(x, y)) for k in ("building", "carriageway", "water")):
            continue
        yield name, x, y, _z(sf, x, y), rot, 1.0