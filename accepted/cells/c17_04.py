"""Cell c17_04 (Lozenets Southwest 2, garage yard by Славище): concrete aprons
around the six garage / warehouse sheds, a worn gravel track from the yard gate
(1777,-663) past the shed doors, and the yard fittings (cabinet, bins, bike racks).
The sheds themselves are drawn by gen/arch/utility; here only the ground."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks.data import Building
from ks import roads

PAD_Z = 0.10         # concrete apron: above the yard patches, below the pavement
DIRT_Z = 0.08        # worn gravel track
PAD_TINT = "#a9a59d"
DIRT_TINT = "#c3b9a3"
OIL = ("#8f8b83", "#b6b2aa", "#7d7a72")

# the garage sheds whose doors face the yard (not the service road)
YARD_SHEDS = ["w166214603", "w166215719", "w166216972", "w166217343", "w166215225", "w1456758559"]

# worn gravel track: gate -> past the long row of garages -> the far sheds
TRACK = [(1777.0, -663.0), (1768.0, -674.0), (1759.0, -686.0), (1750.0, -698.0),
         (1741.0, -710.0), (1733.0, -720.0), (1728.0, -728.0)]
BRANCH = [(1750.0, -698.0), (1740.0, -697.0), (1730.0, -698.0), (1724.0, -700.0)]

PROPS = [
    ("furniture/cabinet", 1758.0, -683.0, 210),
    ("furniture/bin_steel", 1772.0, -660.0, 30),
    ("furniture/bin_steel", 1735.0, -726.0, 120),
    ("furniture/bike_rack", 1770.0, -670.0, 210),
    ("furniture/bike_rack", 1728.0, -703.0, 30),
]


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "yard")
    box = cell_box(cell)
    sf = surfaces(cell)
    covered = shapely.union_all([sf[k] for k in ("carriageway", "pavement", "path_paved", "path_unpaved",
                                                 "parking", "playground", "steps")
                                 if k in sf])
    blds = shapely.union_all([Polygon(ring) for ring in (b["ring"] for b in D.in_cell("buildings", cell))])
    fine = lod == 0
    step = 4 if lod == 0 else 16
    # concrete aprons around the sheds
    for bid in YARD_SHEDS:
        b = Building(D.by_id[bid])
        pad = Polygon(b["ring"]).buffer(2.2).difference(blds).intersection(box).difference(covered)
        if pad.is_empty or pad.area < 2:
            continue
        m.drape("concrete", pad, PAD_Z, step, PAD_TINT)
        if fine:
            for _ in range(3):
                p = pad.representative_point()
                cx, cy = p.x + r.uniform(-2, 2), p.y + r.uniform(-2, 2)
                s = r.uniform(0.4, 1.0)
                q = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(pad)
                if not q.is_empty and q.area > 0.3:
                    m.drape("concrete", q, PAD_Z + 0.02, 2, r.choice(OIL))
    # worn gravel tracks
    for pts, w in ((TRACK, 2.0), (BRANCH, 1.6)):
        line = LineString(pts)
        g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(box).difference(covered)
        if g.is_empty or g.area < 2:
            continue
        m.drape("gravel", g, DIRT_Z, step, DIRT_TINT)
        if fine:
            for _ in range(max(2, int(line.length / 12))):
                p = line.interpolate(r.random() * line.length)
                s = r.uniform(0.8, 1.8)
                q = shapely.box(p.x - s, p.y - s * 0.6, p.x + s, p.y + s * 0.6).intersection(g)
                if not q.is_empty and q.area > 0.4:
                    m.drape("gravel", q, DIRT_Z + 0.02, 2, r.choice(OIL))


def _z(sf, x, y):
    for k in ("pavement", "path_paved", "cycleway", "steps"):
        if k in sf and sf[k].contains(Point(x, y)):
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