"""c-4_31: the seam of zh.k. Lyulin 8 and 6 - bl. 802 / 802П and the newer Ernrot street
blocks on one side, the old village row (houses, garages, sheds) along 3005-та / 400-та on
the other, the Technopolis box at the corner of 400-та and Gen. Kazimir Ernrot.

Filled here (lod 0 only), what the shared modules leave empty:
  - worn gravel desire paths from every stair entrance to the nearest footway;
  - a transformer hut in the courtyard between 802 and the modern Ernrot blocks;
  - clothes lines and small wire-fenced kitchen gardens in the old village row;
  - benches by the entrances, a picnic table at the playground edge, an info board by 802.
Sizes: path 2.0-2.8 m wide, hut 2.4 x 1.8 x 2.5 m, garden fence 1.0 m, beds 1.5 x 0.8 m.
"""
import math
import shapely
from shapely.geometry import Point, LineString, box as sbox
from ks import D, ground, rng, surfaces
from ks import roads as R

PATH_C = "#cfc8bb"
PATH_C2 = "#c6beb0"
HUT_C = "#a9a59b"
PAD_C = "#b0aca2"
DOOR_C = "#4a4a48"
ROOF_C = "#8f8b82"
POST_C = "#8b8274"
WIRE_C = "#77736a"

DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
      "grass": .06, "yard": .06, "wood": .06, "playground": .06, "flowerbed": .06,
      "parking": 0.0, "carriageway": 0.0, "tram_bed": 0.0}

HUT = (-2462.0, 4722.0)
BOARD = (-2472.0, 4734.0)
LINES = [((-2451.0, 4676.0), (-2444.0, 4680.0)), ((-2446.0, 4698.0), (-2439.0, 4701.0))]
GARDENS = [(-2456.0, 4670.0, 6.0, 8.0), (-2441.0, 4688.0, 6.0, 8.0)]
SEC = 17.5


def _ents(cell):
    """Stair entrances on the panel module's own 17.5 m section grid (the data has none)."""
    out = {}
    for b in D.buildings:
        if b["cell"] != cell or (b.get("levels") or 0) < 4 or b["kind"] == "kindergarten":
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


def _free(cell, x, y, keys=("carriageway", "tram_bed", "water", "cut")):
    bx = D.cells[cell]["bounds"]
    if not (bx[0] + 1 <= x <= bx[2] - 1 and bx[1] + 1 <= y <= bx[3] - 1):
        return False                                # stay inside this cell
    if _hs(cell).contains(Point(x, y)):
        return False
    sf = surfaces(cell)
    for k in keys:
        g = sf.get(k)
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return False
    return True


def build(cell, m, lod):
    if lod != 0:
        return
    from ks import Wall
    ents = _ents(cell)
    tgt = _targets(cell)
    clip = sbox(*D.cells[cell]["bounds"])
    for bid, pts in ents.items():
        for (x, y) in pts:
            t = min(tgt, key=lambda v: (v[0] - x) ** 2 + (v[1] - y) ** 2)
            d = math.hypot(t[0] - x, t[1] - y)
            if d > 95 or d < 6:
                continue
            r = rng(bid, x, y, "path")
            _path(m, (x, y), t, r.uniform(2.0, 2.8), r.uniform(-3.5, 3.5), PATH_C if r.random() < .7 else PATH_C2, clip)
    # ---- transformer hut
    x, y = HUT
    z = ground(x, y)
    m.box("concrete", (x, y, z + .06), (3.2, 2.6, .12), color=PAD_C)
    m.box("concrete", (x, y, z + 1.31), (2.4, 1.8, 2.5), color=HUT_C)
    m.box("concrete", (x, y, z + 2.62), (2.7, 2.1, .12), color=ROOF_C)
    w = Wall((x - 1.2, y - .9), (x + 1.2, y - .9), z + .18, z + 2.38)
    m.panel("metal_dark", w, .2, 0, .85, 1.95, n=.015, color=DOOR_C)
    for i in range(4):
        m.panel("metal_dark", w, 1.5, .9 + i * .18, .7, .1, n=.02, color="#6b675e")
    # ---- clothes lines in the old row
    for (a, b) in LINES:
        if not (_free(cell, *a) and _free(cell, *b)):
            continue
        za, zb = ground(*a), ground(*b)
        for (p, zz) in ((a, za), (b, zb)):
            m.tube("metal", [(p[0], p[1], zz), (p[0], p[1], zz + 1.9)], .045, 5, color=POST_C)
        for h in (1.75, 1.45):
            m.tube("metal", [(a[0], a[1], za + h), (b[0], b[1], zb + h)], .012, 4, color=WIRE_C, caps=False)
    # ---- wire-fenced kitchen gardens with raised beds
    for (gx, gy, sx, sy) in GARDENS:
        if not _free(cell, gx, gy):
            continue
        zg = ground(gx, gy)
        corners = [(gx - sx / 2, gy - sy / 2), (gx + sx / 2, gy - sy / 2), (gx + sx / 2, gy + sy / 2), (gx - sx / 2, gy + sy / 2)]
        m.drape("soil", sbox(gx - sx / 2 + .3, gy - sy / 2 + .3, gx + sx / 2 - .3, gy + sy / 2 - .3), .075, 2.0)
        for k in range(4):                                   # fence: posts every 2 m, two wires, gate gap south
            p, q = corners[k], corners[(k + 1) % 4]
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            n = max(2, int(round(L / 2)))
            for i in range(n + 1):
                if k == 0 and .35 < i / n < .65:
                    continue
                t = i / n
                px, py = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
                m.tube("wood", [(px, py, ground(px, py)), (px, py, ground(px, py) + 1.0)], .05, 5, color=POST_C)
            for h in (.55, .85):                                   # two wires; the gate gap stays open
                if k == 0:
                    g0 = (p[0] + (q[0] - p[0]) * .35, p[1] + (q[1] - p[1]) * .35)
                    g1 = (p[0] + (q[0] - p[0]) * .65, p[1] + (q[1] - p[1]) * .65)
                    seg = [(p, g0), (g1, q)]
                else:
                    seg = [(p, q)]
                for s0, s1 in seg:
                    m.tube("metal", [(s0[0], s0[1], ground(*s0) + h), (s1[0], s1[1], ground(*s1) + h)], .008, 4, color=WIRE_C, caps=False)
        for i in range(3):                                   # raised beds
            bx = gx - sx / 2 + 1.2 + i * 1.8
            by = gy + sy / 2 - 1.4
            m.box("wood", (bx, by, ground(bx, by) + .28), (1.5, .8, .44), color="#7d6a54")
            m.polygon("soil", [(bx - .65, by - .3), (bx + .65, by - .3), (bx + .65, by + .3), (bx - .65, by + .3)], ground(bx, by) + .5)
    # ---- info board by the 802 stair
    bx, by = BOARD
    bz = ground(bx, by)
    for sx in (-.55, .55):
        m.tube("metal", [(bx + sx, by, bz), (bx + sx, by, bz + 2.1)], .04, 5)
    m.box("metal_dark", (bx, by, bz + 1.55), (1.3, .1, .95), color="#5d6a70")


def _z(cell, x, y):
    sf = surfaces(cell)
    for k in ("pavement", "path_paved", "grass", "yard", "wood", "playground"):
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
            L = math.hypot(dx, dy)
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
    # picnic table at the edge of the mapped playground
    sf = surfaces(cell)
    g = sf.get("playground")
    if g is not None and not g.is_empty:
        c = g.representative_point()
        px, py = c.x + 3.0, c.y - 3.0
        if _free(cell, px, py):
            yield "furniture/picnic_table", px, py, _z(cell, px, py), 15.0, 1.0
