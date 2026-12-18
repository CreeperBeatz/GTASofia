"""c04_20 - streets and courtyards south of the tram line (blocks 9-11, Суходолска).
Worn footpaths from every staircase door to the pavement, courtyard connectors around
the two pitches, clotheslines between the rows, benches and bins by the doors and the
corner shop, container groups behind the industrial hall. Props stand on grass/yard/
pavement only; the ground surfaces are disjoint so nothing lands in a traffic lane."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box

PATH_W = 1.0
PATH_DZ = 0.09
CHUNK = 7.0
SOIL_TINTS = ("#d9d2c2", "#cfc8b8", "#c8c0b0", "#d4cebc", "#cccbba")
GRAVEL_TINTS = ("#d6d1c6", "#c9c4ba", "#dcd8d0")

CONNECTORS = [
    [(-958.0, 2462.5), (-935.0, 2464.0), (-912.0, 2462.0), (-903.0, 2466.0)],   # along 231/233 south side
    [(-950.0, 2466.0), (-948.0, 2478.0), (-944.0, 2488.0)],                     # -> west pitch
    [(-872.0, 2478.5), (-860.0, 2480.0), (-846.0, 2479.0), (-830.0, 2482.0)],   # along 233 north side -> pitch
    [(-880.0, 2545.0), (-868.0, 2548.0), (-852.0, 2546.0), (-838.0, 2548.0)],   # along 236 south side
    [(-930.0, 2578.0), (-916.0, 2576.0), (-902.0, 2578.0)],                     # corner shop front (block 109?)
    [(-970.0, 2520.0), (-968.0, 2532.0), (-966.0, 2544.0)],                     # between 228 and 190
]

# benches along the pitches and by the corner shop (x, y, rot)
BENCHES = [(-938.5, 2500.0, 0.0), (-938.5, 2530.0, 0.0), (-819.5, 2530.0, 180.0), (-830.0, 2490.5, 90.0),
           (-925.0, 2577.5, 90.0), (-905.0, 2576.5, 90.0)]
BINS = [(-936.5, 2492.0), (-821.5, 2546.0), (-928.0, 2580.5)]


def _sf(cell):
    bx = cell_box(cell)
    out = {}
    for k, g in surfaces(cell).items():
        out[k] = g.intersection(bx) if g is not None else None
    return out


def _entrances(b):
    ring = b["ring"]
    n = len(ring)
    poly = Polygon(ring)
    out = []
    for en in b.get("entrances") or []:
        i = en.get("edge")
        if i is None or not (0 <= i < n):
            continue
        p = np.array(ring[i], float)
        q = np.array(ring[(i + 1) % n], float)
        L = math.dist(p, q)
        at = en.get("at")
        if at is None or not (0.8 < at < L - 0.8):
            continue
        u = (q - p) / L
        nrm = np.array([u[1], -u[0]])
        pt = p + u * at
        if poly.contains(Point(*(pt + nrm))):
            nrm = -nrm
        out.append((pt[0], pt[1], nrm[0], nrm[1]))
    return out


def _back_edge(b):
    ring = b["ring"]
    best, bl = None, -1
    for i, e in enumerate(b["edges"]):
        score = 60.0 - min(e.get("road_dist", 99), 60.0)
        if score > bl:
            bl, best = score, i
    if best is None:
        return None
    p = np.array(ring[best], float)
    q = np.array(ring[(best + 1) % len(ring)], float)
    L = math.dist(p, q)
    if L < 3:
        return None
    u = (q - p) / L
    mid = p + u * L / 2
    nrm = np.array([u[1], -u[0]])
    if Polygon(ring).contains(Point(*(mid + nrm))):
        nrm = -nrm
    return mid[0], mid[1], nrm[0], nrm[1], L


def _wear(cell, m, segs):
    sf = _sf(cell)
    soft = [sf[k] for k in ("grass", "yard") if sf.get(k) is not None]
    if not soft:
        return
    soft = unary_union(soft)
    r = rng(cell, "wear2")
    strips = []
    for s in segs:
        pts = [s[0]] + [(x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5)) for (x, y) in s[1:-1]] + [s[-1]]
        strips.append(LineString(pts).buffer(PATH_W, cap_style=2, join_style=2))
    g = unary_union(strips).intersection(soft)
    if g.is_empty:
        return
    x0, y0, x1, y1 = g.bounds
    cx = math.floor(x0 / CHUNK)
    while cx * CHUNK < x1:
        cy = math.floor(y0 / CHUNK)
        while cy * CHUNK < y1:
            piece = g.intersection(shapely.box(cx * CHUNK, cy * CHUNK, (cx + 1) * CHUNK, (cy + 1) * CHUNK))
            if not piece.is_empty and piece.area > 0.6:
                piece = shapely.make_valid(piece)
                parts = [piece] if piece.geom_type == "Polygon" else list(piece.geoms)
                for q in parts:
                    if q.geom_type != "Polygon" or q.area < 0.6:
                        continue
                    grav = r.random() < 0.22
                    m.drape("gravel" if grav else "soil", q, PATH_DZ, 3.0, r.choice(GRAVEL_TINTS if grav else SOIL_TINTS))
            cy += 1
        cx += 1


def _clothesline(m, x, y, dx):
    z0 = float(ground(x, y))
    H = 1.9
    for px in (x, x + dx):
        m.tube("metal", [(px, y, z0 - 0.05), (px, y, z0 + H)], 0.035, 6, "#787c80")
        m.tube("metal", [(px, y - 0.35, z0 + H - 0.06), (px, y + 0.35, z0 + H - 0.06)], 0.02, 5, "#85898d")
    for sy in (-0.28, 0.24):
        pts = [(x + dx * t, y + sy, z0 + H - 0.08 - 0.14 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 5)]
        m.tube("metal", pts, 0.012, 4, "#b0b3b5")


def build(cell, m, lod):
    if lod > 0:
        return
    segs = list(CONNECTORS)
    for b in D.in_cell("buildings", cell):
        if b["kind"] != "apartments":
            continue
        sf = _sf(cell)
        for (x, y, nx, ny) in _entrances(b):
            tgt, bd = None, 1e18
            for k in ("pavement", "path_paved", "path_unpaved", "carriageway"):
                g = sf.get(k)
                if g is None:
                    continue
                q = nearest_points(Point(x, y), g)[1]
                d = math.dist((x, y), (q.x, q.y))
                if d < bd:
                    bd, tgt = d, (q.x, q.y)
            if tgt is None or bd > 45:
                tgt = (x + nx * 16, y + ny * 16)
            mid = (x + nx * min(bd * 0.5, 8.0), y + ny * min(bd * 0.5, 8.0))
            segs.append([(x + nx * 0.6, y + ny * 0.6), mid, tgt])
    _wear(cell, m, segs)
    for (cx, cy, dx) in ((-890.0, 2483.0, 10.0), (-844.0, 2483.0, 10.0), (-950.0, 2524.0, 9.0),
                         (-878.0, 2556.0, 9.0), (-905.0, 2576.0, 9.0)):
        _clothesline(m, cx, cy, dx)


def place(cell):
    sf = _sf(cell)

    def cls(x, y):
        pt = Point(x, y)
        for k, g in sf.items():
            if g is not None and shapely.covers(g, pt):
                return k
        return None

    DZ = {"pavement": 0.13, "path_paved": 0.13, "path_unpaved": 0.02, "grass": 0.06,
          "yard": 0.06, "pitch": 0.06}
    ok = ("grass", "yard", "path_paved", "pavement", "pitch")
    out = []

    for (x, y, rot) in BENCHES:
        c = cls(x, y)
        if c in ok:
            out.append(("furniture/bench", x, y, float(ground(x, y)) + DZ.get(c, 0.06), rot, 1.0))
    for (x, y) in BINS:
        c = cls(x, y)
        if c in ok:
            out.append(("furniture/bin_steel", x, y, float(ground(x, y)) + DZ.get(c, 0.06), 25.0, 1.0))

    for b in D.in_cell("buildings", cell):
        r = rng(b["id"], "c20props")
        if b["kind"] == "apartments":
            for (x, y, nx, ny) in _entrances(b):
                sx, sy = -ny, nx
                bx, by = x + nx * 1.8 + sx * 2.4, y + ny * 1.8 + sy * 2.4
                c = cls(bx, by)
                if c in ok and r.random() < 0.5:
                    rot = math.degrees(math.atan2(y - by, x - bx))
                    out.append(("furniture/bench", bx, by, float(ground(bx, by)) + DZ.get(c, 0.06), rot, 0.92 + 0.16 * r.random()))
                tx, ty = x + nx * 1.1 - sx * 1.6, y + ny * 1.1 - sy * 1.6
                c = cls(tx, ty)
                if c in ok:
                    out.append(("furniture/bin_steel", tx, ty, float(ground(tx, ty)) + DZ.get(c, 0.06), r.uniform(0, 360), 1.0))
        if b["kind"] in ("apartments", "industrial", "service"):
            be = _back_edge(b)
            if be is not None:
                mx, my, nx, ny, L = be
                n = 1 + (1 if (b["kind"] != "apartments" or r.random() < 0.4) else 0)
                sx, sy = -ny, nx
                for i in range(n):
                    cx, cy = mx + nx * 3.4 + sx * (i * 1.9 - 0.95), my + ny * 3.4 + sy * (i * 1.9 - 0.95)
                    c = cls(cx, cy)
                    if c in ("grass", "yard", "bare", "industrial"):
                        rot = math.degrees(math.atan2(sy, sx)) + r.uniform(-5, 5)
                        out.append(("furniture/container" if r.random() < 0.75 else "furniture/container_green",
                                    cx, cy, float(ground(cx, cy)) + DZ.get(c, 0.06), rot, 1.0))
                        if r.random() < 0.55:
                            out.append(("furniture/trashbag", cx + sx * r.uniform(-1.8, 1.8), cy + sy * r.uniform(-1.8, 1.8),
                                        float(ground(cx, cy)) + DZ.get(c, 0.06), r.uniform(0, 360), r.uniform(0.8, 1.1)))
    return [(k, x, y, z, rot, s) for (k, x, y, z, rot, s) in out
            if -1000.5 <= x <= -799.5 and 2399.5 <= y <= 2600.5]