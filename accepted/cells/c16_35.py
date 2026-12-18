"""c16_35 - Nadezhda 2 south-east: blocks 252/253/271/272, old Nedko Vovoda houses.

Courtyard life the generic modules leave empty: worn gravel footpaths from every
staircase entrance to the street, a couple of clothes lines in the courtyard
between blk 271 and the old houses, benches by the pitch and by blk 252.
"""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06,
       "wood": .06, "playground": .06, "pitch": .06, "flowerbed": .06, "path_unpaved": .02,
       "parking": .0}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
PAVE = ("pavement", "path_paved", "cycleway")


def _cls(sf, x, y):
    p = Point(x, y)
    for k, g in sf.items():
        if g is not None and not g.is_empty and g.contains(p):
            return k
    return None


def _z(x, y, c):
    return float(ground(x, y)) + _DZ.get(c, 0.0)


def _worn(m, g, r, tint):
    """One worn dirt footpath, draped just above the grass it crosses."""
    m.drape("gravel", g, .095, step=2, color=tint)


WORN_TINTS = ("#c9c2b2", "#c2bba9", "#cec7b6", "#bfb8a6", "#d0c9b8")


def entrance_paths(m, cell, sf, ids=None):
    """Worn paths: from each staircase entrance outwards until pavement / road."""
    r = rng(cell, "worn")
    bx0, by0, bx1, by1 = cell_box(cell).bounds
    for b in D.in_cell("buildings", cell):
        if ids and b["id"] not in ids:
            continue
        E = {e["i"]: e for e in b["edges"]}
        for e in b["entrances"]:
            ed = E.get(e["edge"])
            if ed is None or ed.get("party", 0) > .5:
                continue
            ring = b["ring"]
            p0, p1 = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.dist(p0, p1)
            if L < 1:
                continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            x, y = p0[0] + ux * e["at"], p0[1] + uy * e["at"]
            nx, ny = ed["normal"]
            pts = [(x, y)]
            d = 0.0
            while d < 42:
                d += 1.6
                lat = r.uniform(-.8, .8)
                px, py = x + nx * d - ny * lat, y + ny * d + nx * lat
                if not (bx0 - 1 < px < bx1 + 1 and by0 - 1 < py < by1 + 1):
                    break
                c = _cls(sf, px, py)
                if c in _BLOCK and c != "parking":
                    break
                pts.append((px, py))
                if c == "carriageway" or c in PAVE:
                    break
            if len(pts) < 3:
                continue
            g = LineString(pts).buffer(r.uniform(.65, .95), cap_style=1, join_style=1)
            if g.is_empty:
                continue
            g = g.intersection(cell_box(cell))
            if g.is_empty or g.area < 1:
                continue
            _worn(m, g, r, rng((cell, x, y), "wt").choice(WORN_TINTS))


def clothesline(m, x, y, rot, length, r):
    """Two steel poles, one sagging wire, a few faded bits of laundry."""
    z = float(ground(x, y)) + .06
    a = math.radians(rot)
    dx, dy = math.cos(a), math.sin(a)
    for s in (-1, 1):
        px, py = x + dx * length / 2 * s, y + dy * length / 2 * s
        m.tube("metal", [(px, py, z), (px, py, z + 2.0)], .025, 5, "#82868a")
    pts = []
    for i in range(7):
        t = i / 6
        pts.append((x + dx * length * (t - .5), y + dy * length * (t - .5),
                    z + 1.86 - .16 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, .006, 4, "#4c4f52")
    CLOTH = ("#b9c4c9", "#c9bfa8", "#a8b0b9", "#c4a9a0", "#9aa792", "#d3cfc2", "#8f9aa5")
    for i in range(r.randint(2, 4)):
        t = r.uniform(.12, .85)
        cx, cy = x + dx * length * (t - .5), y + dy * length * (t - .5)
        cz = z + 1.86 - .16 * math.sin(math.pi * t)
        w, h = r.uniform(.45, .75), r.uniform(.55, .85)
        sway = r.uniform(-.06, .06)
        col = r.choice(CLOTH)
        m.quad("fabric", (cx - dx * w / 2, cy - dy * w / 2, cz),
               (cx + dx * w / 2, cy + dy * w / 2, cz),
               (cx + dx * w / 2 + sway, cy + dy * w / 2 + sway, cz - h),
               (cx - dx * w / 2 + sway, cy - dy * w / 2 + sway, cz - h), color=col)


def build(cell, m, lod):
    if lod > 0:
        return
    sf = surfaces(cell)
    r = rng(cell, "c16")
    entrance_paths(m, cell, sf)
    # courtyard between blk 271 and the old Nedko Vovoda houses
    clothesline(m, 1424, 5443, 18, 7.0, r)
    clothesline(m, 1441, 5440, 12, 6.0, r)
    # the wedge of grass between the two arms of blk 272
    clothesline(m, 1470, 5412, 105, 6.5, r)


# benches: x, y, facing (deg), kind
BENCHES = [
    (1541, 5534, 250, "bench"),          # by blk 252's stair, looking at the pitch
    (1486, 5528, 0, "bench"),            # west side of the pitch
    (1528, 5540, 185, "bench_iron"),     # east side of the pitch
    (1452, 5447, 300, "bench"),          # courtyard of blk 271
    (1549, 5452, 120, "bench_iron"),     # by the Аванти kiosk
    (1560, 5551, 70, "bench"),           # blk 252 long facade, under the trees
]


def place(cell):
    sf = surfaces(cell)
    for x, y, rot, kind in BENCHES:
        c = _cls(sf, x, y)
        if c is None or c in _BLOCK:
            continue
        yield "furniture/" + kind, x, y, _z(x, y, c), rot + rng(x, y, "br").uniform(-5, 5), 1.0
    # a picnic table by the playground edge and one by the pitch
    yield "furniture/picnic_table", 1508, 5573, float(ground(1508, 5573)) + .06, 20, 1.0