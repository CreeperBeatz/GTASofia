"""c-3_31: the heart of zh.k. Lyulin 8 - five big-panel slabs (bl. 803, 805, 805П, 806, 812,
1982-84, series EPZHs BS-69) around open courtyards of grass, spruces and worn desire paths.

What the shared modules leave empty is filled here (lod 0 only):
  - worn gravel desire paths from every stair entrance to the nearest mapped footway, bent a
    little by the rng so nobody walks a straight line (real courtyards are crooked);
  - two worn cross-spines linking the slabs across the lawns;
  - a transformer hut on a concrete pad in the courtyard between 803 / 812 / 805П;
  - benches and an info board by the entrances, picnic table at the playground edge.
Sizes in metres: path width 2.0-2.8, bench 1.8 long, hut 2.4 x 1.8 x 2.5, posts r 4.5 cm.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

# ---- colours (worn gravel path on grass, dusty concrete hut)
PATH_C = "#cfc8bb"
PATH_C2 = "#c6beb0"
HUT_C = "#a9a59b"
PAD_C = "#b0aca2"
DOOR_C = "#4a4a48"
ROOF_C = "#8f8b82"

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06,
      "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0}

HUT = (-2340.0, 4719.0)          # courtyard between 803, 812 and 805П
BOARD = (-2326.0, 4682.0)        # info board by the 805П stair (the old spot was inside bl. 24)
SPINES = [("w317593275", "w26673141"), ("w317593312", "w26673141"), ("w26673141", "w317593311")]


SEC = 17.5            # staircase section width, same as arch/panel uses


def _ents(cell):
    """Stair entrance points of every block: the data carries none here, so the same
    17.5 m section grid the panel module draws on is mirrored (pushed 1.4 m out)."""
    out = {}
    for b in D.buildings:
        if b["cell"] != cell or (b.get("levels") or 0) < 4:
            continue
        ring = b["ring"]
        pts = []
        for e in b["edges"]:
            if e["party"] > 0.5 or e["len"] < 6:
                continue
            n = max(1, round(e["len"] / SEC))
            i = e["i"] % len(ring)
            p, q = ring[i], ring[(i + 1) % len(ring)]
            for k in range(n):
                t = (k + .5) / n
                x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                nx, ny = e["normal"]
                pts.append((x + nx * 1.4, y + ny * 1.4))
        if pts:
            out[b["id"]] = pts
    return out


def _targets(cell):
    vs = []
    for r in D.in_cell("roads", cell):
        if r["kind"] in ("footway", "path", "steps"):
            vs += [(p[0], p[1]) for p in r["pts"]]
    return vs


def _path(m, a, b, w, bend, mat=PATH_C, clip=None):
    r = rng(a[0], a[1], b[0], b[1], "bend")
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    mx += -dy / L * bend * r.uniform(.4, 1.0)
    my += dx / L * bend * r.uniform(.4, 1.0)
    g = LineString([a, (mx, my), b]).buffer(w / 2, cap_style=2, join_style=1)
    if clip is not None:                      # never spill into the neighbouring cell
        g = g.intersection(clip)
        if g.is_empty:
            return
    m.drape("gravel", g, .085, 2.0, color=mat)


def build(cell, m, lod):
    if lod != 0:
        return
    ents = _ents(cell)
    tgt = _targets(cell)
    clip = sbox(*D.cells[cell]["bounds"])
    # ---- desire paths: entrance -> nearest footway, plus a cross-spine between blocks
    for bid, pts in ents.items():
        for (x, y) in pts:
            t = min(tgt, key=lambda v: (v[0] - x) ** 2 + (v[1] - y) ** 2)
            d = math.hypot(t[0] - x, t[1] - y)
            if d > 95 or d < 4:
                continue
            r = rng(bid, x, y, "path")
            _path(m, (x, y), t, r.uniform(2.0, 2.8), r.uniform(-3.5, 3.5),
                  PATH_C if r.random() < .7 else PATH_C2, clip)
    for a, b in SPINES:
        if a in ents and b in ents:
            _path(m, ents[a][0], ents[b][0], 2.8, 2.0, PATH_C2, clip)
    # ---- transformer hut on its pad
    x, y = HUT
    z = ground(x, y)
    m.box("concrete", (x, y, z + .06), (3.2, 2.6, .12), color=PAD_C)
    m.box("concrete", (x, y, z + .06 + 1.25), (2.4, 1.8, 2.5), color=HUT_C)
    m.box("concrete", (x, y, z + .06 + 2.56), (2.7, 2.1, .12), color=ROOF_C)
    _hut_front(m, x, y, z)
    # ---- info board by the 805П stair
    bx, by = BOARD
    bz = ground(bx, by)
    for sx in (-.55, .55):
        m.tube("metal", [(bx + sx, by, bz), (bx + sx, by, bz + 2.1)], .04, 5)
    m.box("metal_dark", (bx, by, bz + 1.55), (1.3, .1, .95), color="#5d6a70")


def _hut_front(m, x, y, z):
    """Door and vent louvres standing 1.5 cm off the hut's south face."""
    from ks import Wall
    w = Wall((x - 1.2, y - .9), (x + 1.2, y - .9), z + .18, z + 2.38)
    m.panel("metal_dark", w, .2, 0, .85, 1.95, n=.015, color=DOOR_C)
    for i in range(4):
        m.panel("metal_dark", w, 1.5, .9 + i * .18, .7, .1, n=.02, color="#6b675e")


def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + DZ[k]
    for k in ("grass", "yard", "wood", "playground"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return ground(x, y) + DZ[k]
    return ground(x, y)


def place(cell):
    ents = _ents(cell)
    tgt = _targets(cell)
    seen = []
    for bid, pts in ents.items():
        for (x, y) in pts:
            t = min(tgt, key=lambda v: (v[0] - x) ** 2 + (v[1] - y) ** 2)
            dx, dy = t[0] - x, t[1] - y
            L = math.hypot(dx, dy) or 1.0
            if L < 6:
                continue
            ux, uy = dx / L, dy / L
            r = rng(bid, x, y, "seat")
            if r.random() < .45 and all(math.hypot(sx - x, sy - y) > 22 for sx, sy in seen):
                s = r.uniform(5.0, 9.0)
                side = r.choice((-1, 1)) * r.uniform(1.6, 2.4)
                bx, by = x + ux * s - uy * side, y + uy * s + ux * side
                if R.in_lane(bx, by, .3) or not _free(cell, bx, by):
                    continue
                seen.append((bx, by))
                yield "furniture/bench" if r.random() < .6 else "furniture/bench_iron", \
                    bx, by, _z(cell, bx, by), math.degrees(math.atan2(-uy, -ux)) + r.uniform(-6, 6), \
                    r.uniform(.92, 1.05)
            if r.random() < .35:                                   # a second bench a little further on
                s = r.uniform(12.0, 18.0)
                bx, by = x + ux * s + uy * r.choice((-1, 1)) * 2.0, y + uy * s - ux * r.choice((-1, 1)) * 2.0
                if R.in_lane(bx, by, .3) or not _free(cell, bx, by):
                    continue
                yield "furniture/bench_iron_flat", bx, by, _z(cell, bx, by), \
                    math.degrees(math.atan2(-uy, -ux)), r.uniform(.9, 1.0)
    # picnic table where the courtyard narrows, info board already in build()
    px, py = -2360.0, 4712.0
    if _free(cell, px, py):
        yield "furniture/picnic_table", px, py, _z(cell, px, py), 24.0, 1.0


_HSC = {}


def _hs(cell):
    """Union of every building footprint near this cell (the check counts neighbouring ones too)."""
    if cell not in _HSC:
        bx = D.cells[cell]["bounds"]
        near = sbox(bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30)
        g = shapely.union_all([b.poly() for b in D.buildings if b.poly().intersects(near)])
        shapely.prepare(g)
        _HSC[cell] = g
    return _HSC[cell]


def _free(cell, x, y):
    bx = D.cells[cell]["bounds"]
    if not (bx[0] + 1 <= x <= bx[2] - 1 and bx[1] + 1 <= y <= bx[3] - 1):
        return False                                # stay inside this cell
    if _hs(cell).contains(Point(x, y)):
        return False
    sf = surfaces(cell)
    for k in ("carriageway", "tram_bed", "water", "cut"):
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return False
    return True
