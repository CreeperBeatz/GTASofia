"""c42_-5 - the heart of Mladost 1: бл. 73 and 75А, the shop rows 196/197, the
СБАЛОЗ hospital and the post office, with the metro viaduct crossing the north-west
corner. This file adds:
  - worn soil stubs from the mapped staircase doors (бл. 73 x3, the hospital door)
    out to the pavement, walked only until a traffic lane stops them,
  - paved forecourts: the hospital entrance apron, the post office door and a strip
    along the shop front of бл. 196/197 on the service road,
  - a small playground on the grass south of бл. 73 (sand pad + equipment in place),
  - gravel pads under the two mapped waste corners so the containers stand on gravel,
  - one worn line across the east courtyard from 75А to the post office,
  - benches, bins, two bike racks and a drinking fountain on the plazas.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = cell_box("c42_-5")
_S = surfaces("c42_-5")
BLD = unary_union([Polygon(b["ring"]) for b in D.in_cell("buildings", "c42_-5")])
HARD = unary_union([_S[k] for k in ("carriageway", "pavement", "path_paved", "steps", "parking") if k in _S])
SOIL_C = "#bdb29a"
DZ = {"pavement": .13, "path_paved": .13, "yard": .06, "grass": .06, "wood": .06,
      "path_unpaved": .02, "bare": .03, "parking": .0, "carriageway": .0}
WASTE = [(6664.8, -2410.4), (6652.2, -2460.1)]          # mapped waste_disposal points
PLAY = (6683.0, -2582.0)                                 # playground on the grass south of бл.73


def _cls(x, y):
    for n in ("building", "carriageway", "steps", "water", "cut", "parking", "pavement",
              "path_paved", "path_unpaved", "wood", "bare", "yard", "grass"):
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


def _meander(pts, r, amp=2.2):
    """Jittered mid-points, so a worn line never reads as a ruler-straight ribbon."""
    out = [tuple(pts[0])]
    for a, b in zip(pts, pts[1:]):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        w = min(amp, max(.8, .06 * L))
        out.append((mx - dy / L * r.uniform(-w, w), my + dx / L * r.uniform(-w, w)))
        out.append(tuple(b))
    return out


def _worn(m, pts, w, r, lod):
    """A worn soil footpath: meandered buffered line clipped off paved ground."""
    g = _cut(LineString(_meander(pts, r)).buffer(w / 2, cap_style=1, join_style=1))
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
    m.drape(mat, g, dz, 3.0 if lod == 0 else 6.0, "#d5d1c8" if mat == "paving_slab" else "#c2bbaa")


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


def _door(bid, edge, at):
    """World point of a mapped entrance (or poi) on a given edge."""
    b = D.by_id.get(bid)
    if b is None:
        return None
    ring = b["ring"]
    for e in (b.get("entrances") or []) + [p for p in (b.get("pois") or []) if p.get("edge") == edge]:
        if e["edge"] == edge:
            p, q = ring[e["edge"]], ring[(e["edge"] + 1) % len(ring)]
            L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            t = min(e["at"], L) / L
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    return None


def build(cell, m, lod):
    r = rng(cell, "court")
    _stubs(m, "w96072335", 8.0, .95, r, lod)              # бл. 73 staircases
    _stubs(m, "r7407321", 6.0, 1.1, r, lod)               # hospital door
    # ---- paved forecourts ------------------------------------------------------
    h = _door("r7407321", 8, 44.83)
    if h:
        _apron(m, Point(h).buffer(.1), 5.0, "paving_slab", .13, r, lod)
    p = _door("r7407320", 0, 15.53)
    if p:
        _apron(m, Point(p).buffer(.1), 3.6, "paving_slab", .13, r, lod)
    for bid in ("w1574009728", "w1574009727"):
        b = D.by_id.get(bid)
        if b:
            _apron(m, Polygon(b["ring"]), 2.0, "paving_slab", .13, r, lod)
    # ---- worn line across the east courtyard, 75А to the post office -----------
    _worn(m, [(6742, -2516), (6750, -2500), (6756, -2480), (6760, -2460), (6762, -2444)], 1.6, r, lod)
    # ---- playground sand pad south of бл. 73 -----------------------------------
    g = _cut(Point(*PLAY).buffer(3.0, 16))
    if g is not None:
        m.drape("sand", g, .075, 4.0 if lod == 0 else 8.0)
    # ---- gravel pads under the mapped waste corners ----------------------------
    for x, y in WASTE:
        g = _cut(Point(x, y).buffer(2.6, 16))
        if g is not None:
            m.drape("gravel", g, .09, 4.0 if lod == 0 else 8.0, "#c2bbaa")


def place(cell):
    r = rng(cell, "place")
    out = []

    def add(n, x, y, rot, want=("pavement", "path_paved", "yard", "grass", "wood", "path_unpaved"), sc=1.0):
        if not _ok(x, y, want):
            return
        out.append((n, x, y, _z(x, y), rot + r.uniform(-4, 4), sc))

    # hospital plaza: benches and a fountain on the grass north-west of the door
    add("furniture/bench_iron", 6772.0, -2417.6, 315)
    add("furniture/bench_iron", 6770.6, -2416.2, 300)
    add("furniture/drinking_fountain", 6774.1, -2415.5, 315)
    add("furniture/bike_rack", 6772.7, -2414.1, 45)
    add("furniture/bin_steel", 6772.4, -2415.8, 0)
    # post office forecourt
    add("furniture/bench_iron", 6696.8, -2440.6, 45)
    add("furniture/bin_steel", 6695.7, -2439.5, 0)
    add("furniture/bike_rack", 6697.9, -2441.6, 135)
    # shop row 196/197 on the boulevard pavement, and the бл.73 staircase node
    add("furniture/bench_iron", 6666.6, -2513.3, 135)
    add("furniture/bin_steel", 6667.2, -2514.0, 0)
    add("furniture/bench_iron", 6722.3, -2589.0, 225)
    add("furniture/bench_iron", 6709.3, -2575.7, 225)
    add("furniture/bin_steel", 6723.3, -2587.9, 0)
    # playground edge: a bench for the waiting parents
    add("furniture/bench", 6679.0, -2586.0, 90, want=("grass", "yard"))
    # the swing and the slide on the sand
    add("furniture/swing", 6681.5, -2581.0, 115, want=("grass", "yard"), sc=.82)
    add("furniture/slide", 6685.0, -2583.5, -60, want=("grass", "yard"), sc=.82)
    return out