"""c43_-5 - the Младост 1 slab court on Йерусалим: бл. 54, 54А, 54Б and 51, the
Pepco tower, the shop row and the mehana at the south-east corner, with the metro
"Младост I" stair at the west end. This file adds:
  - worn soil stubs from the mapped staircase doors of the four slabs out to the
    pavement, stopped by the traffic lanes,
  - a worn shortcut across the grass from the metro plaza towards the 54А
    staircases (the court links are mapped paved paths already),
  - a paved apron at the electronics shop door and a small one at the mehana,
  - a playground on the grass south-west of бл. 54А (sand pad + equipment in place),
  - furniture at the metro plaza (benches, bin, info board, bike rack, a bollard
    line keeping the plaza clear) and benches/bins on the Йерусалим pavement.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = cell_box("c43_-5")
_S = surfaces("c43_-5")
BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", "c43_-5")])
HARD = unary_union([_S[k] for k in ("carriageway", "pavement", "path_paved", "steps", "parking") if k in _S])
SOIL_C = "#bdb29a"
METRO = (6833.5, -2583.2)                                 # mapped subway_entrance point
PLAY = (6840.0, -2432.0)                                  # playground on the grass SW of бл.54А
DZ = {"pavement": .13, "path_paved": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "parking": .0, "carriageway": .0}


def _cls(x, y):
    for n in ("building", "carriageway", "steps", "water", "cut", "parking", "pavement",
              "path_paved", "path_unpaved", "bare", "yard", "grass"):
        g = _S.get(n)
        if g is not None and g.contains(Point(x, y)):
            return n
    return None


def _ok(x, y, want=("pavement", "path_paved", "yard", "grass", "wood", "path_unpaved")):
    if R.in_lane(x, y, .35):
        return False
    if BLD.contains(Point(x, y)):
        return False
    return _cls(x, y) in want


def _z(x, y):
    return float(ground(x, y)) + DZ.get(_cls(x, y) or "grass", .06)


def _cut(g):
    if g is None or g.is_empty:
        return None
    g = g.intersection(CELL).difference(HARD).difference(BLD)
    return None if g.is_empty else g


def _worn(m, pts, w, r, lod):
    """A worn soil footpath: meandered buffered line clipped off paved ground."""
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        out.append((mx - dy / L * r.uniform(-1.1, 1.1), my + dx / L * r.uniform(-1.1, 1.1)))
        out.append(tuple(b))
    g = _cut(LineString(out).buffer(w / 2, cap_style=1, join_style=1))
    if g is None:
        return
    parts = [p for p in shapely.get_parts(g) if p.area >= 1.5]
    if not parts:
        return
    m.drape("soil", unary_union(parts), .08, 2.5 if lod == 0 else 6.0, r.choice((SOIL_C, "#b0a48c")))


def _apron(m, poly, buf, mat, dz, r, lod):
    g = _cut(poly.buffer(buf, join_style=2))
    if g is None or g.area < .5:
        return
    m.drape(mat, g, dz, 3.0 if lod == 0 else 6.0, "#d5d1c8")


def _stubs(m, bid, max_reach, half, r, lod):
    """Worn soil stubs from every mapped door, along the outward normal."""
    b = D.by_id.get(bid)
    if b is None:
        return
    poly = Polygon(b["ring"])
    ring = b["ring"]
    for e in b.get("entrances") or []:
        i = e["edge"]
        p, q = ring[i], ring[(i + 1) % len(ring)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.1:
            continue
        t = e["at"] / L
        dx, dy = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        ex, ey = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = ey, -ex
        if poly.contains(Point(dx + nx * 0.6, dy + ny * 0.6)):
            nx, ny = -nx, -ny
        end, s = None, 0.8
        while s <= max_reach:
            px, py = dx + nx * s, dy + ny * s
            if R.in_lane(px, py, 0.3) or BLD.contains(Point(px, py)):
                break
            end = (px, py)
            s += 0.5
        if end is None or math.hypot(end[0] - dx, end[1] - dy) < 1.4:
            continue
        g = _cut(LineString([(dx, dy), end]).buffer(half, 6))
        if g is None:
            continue
        parts = [p for p in shapely.get_parts(g) if p.area >= 1.0]
        if not parts:
            continue
        m.drape("soil", unary_union(parts), .08, 2.5 if lod == 0 else 6.0, r.choice((SOIL_C, "#b0a48c")))


def build(cell, m, lod):
    r = rng(cell, "court")
    _stubs(m, "w223668787", 8.0, .95, r, lod)             # бл. 54А staircases
    _stubs(m, "w477685400", 7.0, .95, r, lod)             # бл. 54Б
    _stubs(m, "w166111939", 7.0, .95, r, lod)             # бл. 51
    _stubs(m, "w166111992", 6.0, .95, r, lod)             # бл. 54 garage doors
    _stubs(m, "w142686783", 5.0, .95, r, lod)             # electronics shop door
    # ---- the court links are mapped as paved paths already; only the metro
    # plaza gets a worn shortcut across the grass, west of the shop row ----------
    _worn(m, [(6846, -2560), (6842, -2548), (6840, -2536)], 1.4, r, lod)
    # ---- shop aprons -------------------------------------------------------------
    b = D.by_id.get("w142686783")
    if b:
        _apron(m, Polygon(b["ring"]), 2.2, "paving_slab", .13, r, lod)
    b = D.by_id.get("w297716990")
    if b:
        _apron(m, Polygon(b["ring"]), 1.6, "paving_slab", .13, r, lod)
    # ---- playground sand pad SW of бл. 54А ---------------------------------------
    g = _cut(Point(*PLAY).buffer(3.0, 16))
    if g is not None:
        m.drape("sand", g, .075, 4.0 if lod == 0 else 8.0)


def place(cell):
    r = rng(cell, "place")
    out = []

    def add(n, x, y, rot, want=("pavement", "path_paved", "yard", "grass", "wood", "path_unpaved"), sc=1.0):
        if not _ok(x, y, want):
            return
        out.append((n, x, y, _z(x, y), rot + r.uniform(-4, 4), sc))

    # metro plaza: benches facing the stair, bin, info board, bike rack
    add("furniture/bench_iron", 6828.0, -2578.0, 315)
    add("furniture/bench_iron", 6839.0, -2576.0, 230)
    add("furniture/bin_steel", 6831.0, -2580.0, 0)
    add("furniture/info_board", 6836.0, -2577.0, 250)
    add("furniture/bike_rack", 6826.0, -2576.0, 90)
    # bollard line along the plaza edge towards the road
    for i in range(4):
        add("furniture/bollard", 6832.1 + i * 2.7, -2581.5, 0)
    # the court: benches and bins at the worn links
    add("furniture/bench_iron", 6866.0, -2512.0, 20)
    add("furniture/bin_steel", 6868.0, -2510.0, 0)
    add("furniture/bench_iron", 6900.0, -2494.0, 90)
    # Йерусалим pavement by the metro bus stop
    add("furniture/bench_iron", 6916.0, -2556.0, 270)
    add("furniture/bike_rack", 6913.0, -2555.5, 45)
    # the mehana corner
    add("furniture/bin_steel", 6977.0, -2414.0, 0)
    add("furniture/bench_iron", 6979.0, -2417.0, 270)
    # playground: bench for the parents, swing and slide on the sand
    add("furniture/bench", 6836.0, -2436.0, 45, want=("grass", "yard"))
    add("furniture/swing", 6838.0, -2431.0, 115, want=("grass", "yard"), sc=.82)
    add("furniture/slide", 6843.0, -2434.0, -60, want=("grass", "yard"), sc=.82)
    return out