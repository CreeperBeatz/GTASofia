"""Cell c16_02 (Патешкото езеро park): a small paved deck along the west shore of
the duck pond with benches facing the water, two worn gravel shortcuts from the
gate to the pond, flower beds flanking the gate (1414,-1065), and the park
fittings the map data does not carry (info board, bins, drinking fountain, park
lamps, two picnic tables)."""
import math
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import ground, rng, surfaces, cell_box
from ks import roads

DECK_Z = 0.13        # boardwalk / deck, same as pavement
DIRT_Z = 0.08        # worn gravel shortcut
SOIL_Z = 0.08
DECK_TINT = "#c6c2b8"
DIRT_TINT = "#c3b9a3"
SOIL_COL = "#8a7a62"
KERB_H = 0.10
# mostly muted shrub greens with sparse flower accents - the bed should read green
GREENS = ["#57683c", "#63734a", "#4c5c33", "#6d7a52", "#5a6e42"]
FLOWERS = ["#a04848", "#b8963e", "#c9c2b2", "#8a6a4a"]
PATCH = ("#b2aea4", "#a8a49a", "#9d998f", "#d6d2c8")

DECK = (1515.5, -1093.0, 1524.5, -1041.0)     # west shore of the pond
SHORTCUTS = [
    ([(1420.0, -1062.0), (1445.0, -1058.0), (1470.0, -1060.0), (1495.0, -1064.0), (1516.0, -1068.0)], 1.8),
    ([(1422.0, -1076.0), (1450.0, -1082.0), (1480.0, -1086.0), (1510.0, -1088.0), (1519.0, -1089.0)], 1.6),
]
BEDS = [((1416.5, -1059.0), 2.2, 1.5), ((1416.5, -1070.0), 2.2, 1.5)]

PROPS = [
    ("furniture/bench_iron", 1520.5, -1085.0, 0),     # on the deck, facing the water
    ("furniture/bench_iron", 1520.5, -1068.0, 0),
    ("furniture/bench_iron", 1520.5, -1051.0, 0),
    ("lights/lamp_park", 1522.5, -1092.5, 0),
    ("lights/lamp_park", 1521.5, -1059.0, 0),
    ("furniture/info_board", 1418.5, -1063.0, 90),
    ("furniture/bin_steel", 1424.0, -1052.0, 0),
    ("furniture/bin_steel", 1424.0, -1078.0, 0),
    ("furniture/drinking_fountain", 1452.0, -1044.0, 90),
    ("furniture/picnic_table", 1441.0, -1040.0, 20),
    ("furniture/picnic_table", 1448.0, -1090.0, -30),
]


def _dbl(m, mat, A, B, C, D, color=None):
    m.tri(mat, [A, B, C, A, C, D, C, B, A, D, C, A], None, color)


def _clump(m, x, y, z, w, h, color):
    for rot in (0, math.pi / 2):
        ca, sa = math.cos(rot), math.sin(rot); dx, dy = ca * w / 2, sa * w / 2
        _dbl(m, "plastic", (x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + h), (x - dx, y - dy, z + h), color)


def _ellipse(cx, cy, rx, ry):
    return Polygon([(cx + rx * math.cos(2 * math.pi * i / 20), cy + ry * math.sin(2 * math.pi * i / 20))
                    for i in range(20)])


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "park")
    box = cell_box(cell)
    sf = surfaces(cell)
    covered = shapely.union_all([sf[k] for k in ("building", "carriageway", "path_paved", "path_unpaved",
                                                 "steps", "water")
                                 if k in sf])
    fine = lod == 0
    step = 4 if lod == 0 else 16
    # the deck along the west shore
    g = shapely.box(*DECK).intersection(box).difference(covered)
    if not g.is_empty and g.area > 2:
        m.drape("paving_slab", g, DECK_Z, step, DECK_TINT)
        if fine:
            for _ in range(4):
                p = g.representative_point()
                cx, cy = p.x + r.uniform(-1.5, 1.5), p.y + r.uniform(-3, 3)
                s = r.uniform(0.5, 1.1)
                q = shapely.box(cx - s, cy - s * 0.7, cx + s, cy + s * 0.7).intersection(g)
                if not q.is_empty and q.area > 0.3:
                    m.drape("paving_slab", q, DECK_Z + 0.02, 2, r.choice(PATCH))
    # worn gravel shortcuts
    for pts, w in SHORTCUTS:
        line = LineString(pts)
        g = line.buffer(w / 2, cap_style=1, join_style=1).intersection(box).difference(covered)
        if g.is_empty or g.area < 2:
            continue
        m.drape("gravel", g, DIRT_Z, step, DIRT_TINT)
        if fine:
            for _ in range(max(2, int(line.length / 14))):
                p = line.interpolate(r.random() * line.length)
                s = r.uniform(0.7, 1.6)
                q = shapely.box(p.x - s, p.y - s * 0.6, p.x + s, p.y + s * 0.6).intersection(g)
                if not q.is_empty and q.area > 0.4:
                    m.drape("gravel", q, DIRT_Z + 0.02, 2, r.choice(PATCH))
    # flower beds flanking the gate
    for (cx, cy), rx, ry in BEDS:
        g = _ellipse(cx, cy, rx, ry).intersection(box).difference(covered)
        if g.is_empty or g.area < 1:
            continue
        m.drape("soil", g, SOIL_Z, step, SOIL_COL)
        if not fine:
            continue
        ring = list(g.exterior.coords)
        m.sweep("kerb", [(-.05, 0), (.05, 0), (.05, KERB_H), (-.05, KERB_H)], ring, closed=True,
                z=lambda xs, ys: ground(xs, ys) + SOIL_Z - 0.06, caps=False, color="#b6b2a6")
        inner = g.buffer(-.25)
        x0, y0, x1, y1 = inner.bounds
        for _ in range(46):
            for _ in range(6):
                px, py = r.uniform(x0, x1), r.uniform(y0, y1)
                if inner.contains(Point(px, py)):
                    break
            else:
                continue
            if r.random() < 0.72:
                col = r.choice(GREENS)
                h = r.uniform(.20, .34)
            else:
                col = r.choice(FLOWERS)
                h = r.uniform(.14, .22)
            _clump(m, px, py, ground(px, py) + SOIL_Z, r.uniform(.28, .5), h, col)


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