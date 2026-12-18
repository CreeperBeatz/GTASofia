"""c-5_06 - streets and courtyards of the old village lanes 686-та / 693-та and the
new front row on Боряна (Овча купел, village edge).

The generic modules lay roads, pavements, trees and the buildings. This file adds what
the data leaves empty:
  build()  - worn earth paths from the house doors to the lane (the village shortcut),
             clothes lines and small fenced garden plots behind the houses,
             a gravel apron in front of the garage rows.
  place()  - benches and bins by the shops of бл. Боряна 52 and the brick block,
             a waste container group, benches on Боряна pavement, a few cars
             parked behind the houses.
"""
import math
import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as RO

ROAD_KINDS = ("primary", "secondary", "tertiary", "residential", "service",
              "unclassified", "living_street", "pedestrian", "footway", "path", "cycleway", "track")
SOFT = ("grass", "yard", "bare")                    # surfaces a worn path may cross
PATH_W = 0.65                                       # half width of a worn path
POLE_H = 1.9                                        # clothes-line poles
LINE_Z = 1.72                                       # wire height on the poles


def _near(bx, pad=45):
    """(road lines, blocked areas) around a cell: blocked = buildings near + lanes."""
    q = sbox(bx[0] - pad, bx[1] - pad, bx[2] + pad, bx[3] + pad)
    roads = []
    for r in D.roads:
        if r["kind"] not in ROAD_KINDS or len(r.get("pts", [])) < 2:
            continue
        g = LineString([p[:2] for p in r["pts"]])
        if g.intersects(q):
            roads.append((g, r))
    hard = shapely.union_all([Polygon(b["ring"]) for b in D.buildings
                              if b.get("ring") and sbox(*bx).buffer(pad).intersects(sbox(*Polygon(b["ring"]).bounds))])
    return roads, hard


def _soft(sf, bx):
    parts = [sf[k] for k in SOFT if sf.get(k) is not None and not sf[k].is_empty]
    g = shapely.union_all(parts) if parts else Polygon()
    return g.intersection(sbox(*bx))


def _free(x, y, hard, margin=.15):
    """A spot is free when no building covers it and no car drives over it."""
    if hard.covers(Point(x, y)):
        return False
    return not RO.in_lane(x, y, margin)


def _worn(m, sf, bx, door, roads, r, w=PATH_W):
    """One worn path: door point to the nearest street, only over grass/yard."""
    best, bd = None, 1e18
    for g, rec in roads:
        q = nearest_points(Point(*door), g)[1]
        d = (q.x - door[0]) ** 2 + (q.y - door[1]) ** 2
        if d < bd:
            bd, best = d, (q.x, q.y)
    if best is None or bd > 45 ** 2:
        return
    g = LineString([door, best]).buffer(w * r.uniform(.85, 1.15), cap_style=1).intersection(_soft(sf, bx))
    if g.is_empty or g.area < 1.5:
        return
    m.drape("soil", g, .09, 2, "#8a7a63")


def _door_of(b):
    """Point just outside the wall at the main door: the mapped entrance if there is one."""
    R = b.ring
    ent = b.entrances or []
    if ent:
        e = [e for e in b.edges if e["i"] == ent[0]["edge"]]
        if e:
            e = e[0]; p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
            t = min(max(ent[0].get("at", 0), 0), e["len"]) / max(e["len"], .01)
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            n = np.array(e["normal"], float); n = n / (np.hypot(*n) or 1)
            return (x + n[0] * .4, y + n[1] * .4)
    e = b.main_edge(); p, q = R[e["i"]], R[(e["i"] + 1) % len(R)]
    x = (p[0] + q[0]) / 2; y = (p[1] + q[1]) / 2
    n = np.array(e["normal"], float); n = n / (np.hypot(*n) or 1)
    return (x + n[0] * .4, y + n[1] * .4)


def _pole(m, x, y, h=POLE_H):
    z = float(ground(x, y))
    m.box("wood", (x, y, z + h / 2), (.09, .09, h), 0, "#7a6a55")


def _wire(m, pts, r=.014, col="#8b9095"):
    m.tube("rail", [(x, y, float(ground(x, y)) + z) for x, y, z in pts], r, 4, col)


def _fence_run(m, p, q, hard, h=1.05, col="#8b9095"):
    """One fence segment: posts every 2.4 m where the ground is free, two wires between."""
    L = math.dist(p, q)
    if L < .4:
        return
    n = max(2, int(L / .8) + 1)
    pts = [(p[0] + (q[0] - p[0]) * t / (n - 1), p[1] + (q[1] - p[1]) * t / (n - 1)) for t in range(n)]
    if not all(_free(x, y, hard, .1) for x, y in pts):
        return
    for i, (x, y) in enumerate(pts):
        if i % 3 == 0 or i == n - 1:                 # posts every ~2.4 m
            z = float(ground(x, y))
            wood = col == "#7d6a52"
            m.box("wood" if wood else "metal_dark", (x, y, z + h / 2), (.07, .07, h), 0, "#7d6a52" if wood else "#6f7a80")
    for hz in (.45, .95 if h > 1 else h * .9):
        _wire(m, [(x, y, hz) for x, y in pts], col=col)


def _clothesline(m, p, q, hard, r):
    """Two poles and a sagging wire, a few shirts on it."""
    L = math.dist(p, q)
    if L < 3 or L > 12:
        return
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    if not all(_free(x, y, hard, .2) for x, y in (p, q, mid)):
        return
    _pole(m, *p); _pole(m, *q)
    z0 = float(ground(*p)) + LINE_Z; z1 = float(ground(*q)) + LINE_Z
    m.tube("rail", [(p[0] + (q[0] - p[0]) * t / 4, p[1] + (q[1] - p[1]) * t / 4,
                     z0 + (z1 - z0) * t / 4 - .18 * math.sin(math.pi * t / 4)) for t in range(5)], .012, 4, "#5a5a58")
    for t in (.3, .55, .75):                         # laundry
        if r.random() < .7:
            x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t
            z = z0 + (z1 - z0) * t - .18 * math.sin(math.pi * t)
            c = r.choice(["#c8c2b2", "#8fa3b8", "#b8a48f", "#a8b8a0", "#d0cabc"])
            w = .28 * r.uniform(.8, 1.2)
            m.quad("fabric", (x - w, y, z), (x + w, y, z), (x + w * 1.1, y, z - .62), (x - w * 1.1, y, z - .62), c)


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod:
        return                                      # lod 1+: nothing; these details read at street level
    bx = D.cells[cell]["bounds"]
    r = rng(cell, "details")
    sf = surfaces(cell)
    roads, hard = _near(bx)

    # ---- worn paths from the doors of the houses to the lane
    for b in D.in_cell("buildings", cell):
        if b["kind"] in ("garage", "shed", "roof", "carport"):
            continue
        if not [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 26]:
            continue
        if r.random() > .75 and b["levels"] <= 2:
            continue                                # not every house shows a path
        _worn(m, sf, bx, _door_of(b), roads, r, w=.62 if b["levels"] > 2 else PATH_W)

    # ---- gravel apron in front of the garage rows (west end of 693-та)
    gar = [b for b in D.in_cell("buildings", cell) if b["kind"] == "garage"]
    for b in gar:
        d = _door_of(b)
        g = Point(d).buffer(4.5, resolution=8).intersection(_soft(sf, bx))
        if g.is_empty or g.area < 6:
            continue
        m.drape("gravel", g, .05, 2)

    # ---- clothes lines behind a few village houses
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes", "detached", "apartments") and b["levels"] <= 2]
    n = 0
    inb = sbox(bx[0] + .5, bx[1] + .5, bx[2] - .5, bx[3] - .5)
    for b in houses:
        if n >= 7 or r.random() > .5:
            continue
        cx, cy = b["centre"]
        e = b.main_edge(); nx, ny = e["normal"]
        bx0 = cx - nx * 7; by0 = cy - ny * 7         # behind the house
        ang = math.atan2(ny, nx)
        p = (bx0 - 3 * math.sin(ang), by0 + 3 * math.cos(ang))
        q = (bx0 + 3 * math.sin(ang), by0 - 3 * math.cos(ang))
        if inb.covers(Point(*p)) and inb.covers(Point(*q)) and _free(p[0], p[1], hard, .2) and _free(q[0], q[1], hard, .2):
            _clothesline(m, p, q, hard, r)
            n += 1

    # ---- small fenced garden plots between the houses of 693-та
    for (cx, cy, a, b, ang) in ((-2678, -262, 7, 4.5, 4), (-2745, -258, 6, 4, -8), (-2664, -305, 6.5, 4, 0)):
        if not all(_free(cx + dx, cy + dy, hard, .2) for dx, dy in ((0, 0), (a / 2, 0), (-a / 2, 0), (0, b / 2), (0, -b / 2))):
            continue
        g = shapely.affinity.translate(shapely.affinity.rotate(sbox(-a / 2, -b / 2, a / 2, b / 2), ang, origin=(0, 0)), cx, cy)
        g = g.intersection(sbox(*bx))
        if g.is_empty or g.area < 8:
            continue
        m.drape("soil", g, .1, 2, "#6e5843")
        rect = list(g.exterior.coords)
        for i in range(len(rect) - 1):
            _fence_run(m, rect[i], rect[i + 1], hard, h=.9, col="#7d6a52")


# ------------------------------------------------------------------ place
def place(cell):
    bx = D.cells[cell]["bounds"]; sf = surfaces(cell)
    roads, hard = _near(bx)
    pave = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None])
    soft = _soft(sf, bx)

    def put(name, x, y, rot, dz=None):
        if not _free(x, y, hard, .3):
            return []
        if dz is None:
            dz = .13 if pave.covers(Point(x, y)) else .06
        return [(name, x, y, float(ground(x, y)) + dz, rot, 1.0)]

    def face_road(x, y):
        """rotation so the prop's front (+x) looks away from the nearest road"""
        best, bd = None, 1e18
        for g, rec in roads:
            q = nearest_points(Point(x, y), g)[1]
            d = (q.x - x) ** 2 + (q.y - y) ** 2
            if d < bd:
                bd, best = d, q
        return math.degrees(math.atan2(y - best.y, x - best.x)) if best else 0.0

    # ---- Боряна front: shops of бл. 52 and the brick blocks get benches, bins, containers
    b = D.by_id["w174765938"]
    for e, at in ((2, 14.05), (2, 27.81)):
        R = b["ring"]; p, q = R[e], R[(e + 1) % len(R)]
        ed = [x for x in b["edges"] if x["i"] == e][0]
        t = min(at, ed["len"]) / max(ed["len"], .01)
        x = p[0] + (q[0] - p[0]) * t + ed["normal"][0] * 1.2
        y = p[1] + (q[1] - p[1]) * t + ed["normal"][1] * 1.2
        yield from put("furniture/bin_steel", x, y, 0)
    d = _door_of(b)
    yield from put("furniture/bench", d[0] - 3.0, d[1] + 1.5, face_road(*d))
    yield from put("furniture/bike_rack", d[0] + 4.0, d[1] + 1.0, face_road(*d))
    yield from put("furniture/container_green", d[0] - 16, d[1] - 2, 15)
    yield from put("furniture/container", d[0] - 17.6, d[1] - 2, 15)
    yield from put("furniture/trashbag", d[0] - 14.8, d[1] - 1.2, 30)

    b = D.by_id["w1381655880"]
    d = _door_of(b)
    yield from put("furniture/bench", d[0] + 2.5, d[1] + 1.2, face_road(*d))
    yield from put("furniture/bin_steel", d[0] + 3.8, d[1] + .8, 0)

    b = D.by_id["w174758679"]
    d = _door_of(b)
    yield from put("furniture/bin_steel", d[0] + 2.0, d[1] + 1.0, 0)
    yield from put("furniture/container", d[0] - 12, d[1] - 1, -20)

    # ---- the shop pavilion on 686-та: a bench and a bin by the door
    b = D.by_id["w174758657"]
    d = _door_of(b)
    yield from put("furniture/bench", d[0] + 1.5, d[1] + 1.5, face_road(*d))
    yield from put("furniture/bin_steel", d[0] + 2.6, d[1] + .9, 0)

    # ---- a few cars parked behind the village houses
    r = rng(cell, "cars")
    names = ["vehicles/punto", "vehicles/hatch", "vehicles/logan", "vehicles/suzuki", "vehicles/wagon", "vehicles/vaz", "vehicles/ducato"]
    houses = [b for b in D.in_cell("buildings", cell) if b["kind"] in ("house", "yes") and b["levels"] <= 2]
    r.shuffle(houses)
    n = 0
    for b in houses:
        if n >= 5:
            break
        cx, cy = b["centre"]
        e = b.main_edge()
        x, y = cx - e["normal"][0] * 6.5, cy - e["normal"][1] * 6.5      # behind the house
        if not soft.covers(Point(x, y)) or not _free(x, y, hard, 1.2) or hard.distance(Point(x, y)) < 2.6:
            continue
        yield names[n % len(names)], x, y, float(ground(x, y)), r.uniform(0, 360), 1.0
        n += 1