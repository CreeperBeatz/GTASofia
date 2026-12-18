"""c04_22 - streets and courtyards, west end of Ж.к. Западен парк (blocks 33А, 109-123).
Worn dirt footpaths from every staircase door to the pavement, courtyard connectors,
clotheslines in the back yards, benches and bins by the doors, container groups at the
back of the blocks, and the mapped playground gets its equipment. Everything sits on
grass/yard only (the ground surfaces are disjoint, so nothing lands on roads or roofs)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces, cell_box

PATH_W = 1.0        # half-width of a worn footpath strip
PATH_DZ = 0.09       # above terrain: grass is drawn at 0.06, so 3 cm clear
CHUNK = 7.0          # side of one tinted patch of worn dirt
SOIL_TINTS = ("#d9d2c2", "#cfc8b8", "#c8c0b0", "#d4cebc", "#cccbba")
GRAVEL_TINTS = ("#d6d1c6", "#c9c4ba", "#dcd8d0")

# courtyard connectors: worn strips linking the big lawns (drawn, buffered below)
CONNECTORS = [
    [(-968.0, 2801.5), (-967.0, 2824.0), (-965.5, 2843.0), (-964.5, 2857.5)],   # south road -> playground
    [(-981.0, 2824.5), (-960.0, 2823.0), (-944.0, 2826.0), (-936.0, 2830.0)],   # along block 109 south side
    [(-941.0, 2896.0), (-940.5, 2910.0), (-941.5, 2924.0)],                     # between 121 and the panel
    [(-941.5, 2924.0), (-955.0, 2930.0), (-963.5, 2938.0)],                     # -> parking lot
    [(-925.0, 2940.0), (-916.0, 2938.0), (-908.0, 2941.0)],                     # kindergarten gate spur
]


def _sf(cell):
    bx = cell_box(cell)
    out = {}
    for k, g in surfaces(cell).items():
        out[k] = g.intersection(bx) if g is not None else None
    return out


def _entrances(b):
    """(x, y, outward nx, ny) of every usable door of one building"""
    ring = b["ring"]
    n = len(ring)
    poly = Polygon(ring)
    c = np.array(poly.centroid.coords[0])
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
        if poly.contains(Point(*(pt + nrm))):        # normal points inside: flip
            nrm = -nrm
        out.append((pt[0], pt[1], nrm[0], nrm[1]))
    return out


def _back_edge(b):
    """midpoint + outward normal of the edge farthest from any road (back yard side)"""
    ring = b["ring"]
    best, bl = None, -1
    for i, e in enumerate(b["edges"]):
        rd = e.get("road_dist", 99)
        score = 60.0 - min(rd, 60.0)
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
    poly = Polygon(ring)
    if poly.contains(Point(*(mid + nrm))):
        nrm = -nrm
    return mid[0], mid[1], nrm[0], nrm[1], L


def _wear(cell, m, segs, widths=(PATH_W,)):
    """drape worn dirt where the given lines run, on grass/yard only"""
    sf = _sf(cell)
    soft = [sf[k] for k in ("grass", "yard") if sf.get(k) is not None]
    if not soft:
        return
    soft = unary_union(soft)
    r = rng(cell, "wear2")
    strips = []
    for s in segs:
        pts = [s[0]] + [(x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5)) for (x, y) in s[1:-1]] + [s[-1]]
        w = r.choice(widths)
        strips.append(LineString(pts).buffer(w, cap_style=2, join_style=2))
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
                    tint = r.choice(GRAVEL_TINTS) if r.random() < 0.22 else r.choice(SOIL_TINTS)
                    m.drape("soil" if tint in SOIL_TINTS else "gravel", q, PATH_DZ, 3.0, tint)
            cy += 1
        cx += 1


def _clothesline(m, x, y, dx):
    """two galvanised poles with a cross arm and two sagging wires, along +dx"""
    z0 = float(ground(x, y))
    H = 1.9
    for px in (x, x + dx):
        m.tube("metal", [(px, y, z0 - 0.05), (px, y, z0 + H)], 0.035, 6, "#787c80")
        m.tube("metal", [(px, y - 0.35, z0 + H - 0.06), (px, y + 0.35, z0 + H - 0.06)], 0.02, 5, "#85898d")
    for sy in (-0.28, 0.24):
        pts = []
        for t in np.linspace(0, 1, 5):
            sag = 0.14 * math.sin(math.pi * t)
            pts.append((x + dx * t, y + sy, z0 + H - 0.08 - sag))
        m.tube("metal", pts, 0.012, 4, "#b0b3b5")


def build(cell, m, lod):
    if lod > 0:
        return                                   # far view: the plain ground is enough
    segs = list(CONNECTORS)
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "kindergarten", "retail", "commercial"):
            continue
        for (x, y, nx, ny) in _entrances(b):
            # door -> 2.5 m out -> nearest paved spot (or 16 m if there is none)
            sf = _sf(cell)
            tgt = None
            bd = 1e18
            for k in ("pavement", "path_paved", "path_unpaved", "parking", "carriageway"):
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
    # clotheslines in the back yards, only where the ground is quiet
    for (cx, cy, dx) in ((-938.0, 2906.0, 9.0), (-966.0, 2884.0, 9.0), (-955.0, 2960.0, 9.0)):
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
          "yard": 0.06, "playground": 0.06, "parking": 0.13, "wood": 0.06}
    ok = ("grass", "yard", "path_paved", "pavement", "playground", "path_unpaved")
    out = []

    # --- the mapped playground gets its equipment (area x -975..-956, y 2857..2880)
    pg = sf.get("playground")
    if pg is not None and not pg.is_empty:
        items = [("swing", -968.0, 2860.0, 25), ("slide", -962.5, 2860.5, 200),
                 ("climbing_frame", -971.5, 2873.5, 110), ("spring_rider", -962.0, 2877.0, 300),
                 ("seesaw", -972.0, 2862.0, 90)]
        for name, x, y, rot in items:
            if pg.covers(Point(x, y)):
                out.append(("furniture/" + name, x, y, float(ground(x, y)) + 0.06, rot, 1.0))
        # a bench and a bin at the playground edge, facing the equipment
        for (x, y, rot) in ((-957.6, 2860.0, 180.0), (-958.0, 2877.5, 180.0)):
            c = cls(x, y)
            if c in ok:
                out.append(("furniture/bench", x, y, float(ground(x, y)) + DZ.get(c, 0.06), rot, 1.0))
        x, y = -955.8, 2868.0
        c = cls(x, y)
        if c in ok:
            out.append(("furniture/bin_steel", x, y, float(ground(x, y)) + DZ.get(c, 0.06), 40.0, 1.0))

    # --- benches and bins by the staircase doors, container groups at the back
    for b in D.in_cell("buildings", cell):
        if b["kind"] not in ("apartments", "kindergarten"):
            continue
        r = rng(b["id"], "c22props")
        doors = _entrances(b)
        for i, (x, y, nx, ny) in enumerate(doors):
            sx, sy = -ny, nx                        # along the facade
            bx, by = x + nx * 1.6 + sx * 2.2, y + ny * 1.6 + sy * 2.2
            c = cls(bx, by)
            rot = math.degrees(math.atan2(y - by, x - bx))
            if c in ok and r.random() < 0.55:
                out.append(("furniture/bench", bx, by, float(ground(bx, by)) + DZ.get(c, 0.06), rot, 0.92 + 0.16 * r.random()))
            tx, ty = x + nx * 1.1 - sx * 1.5, y + ny * 1.1 - sy * 1.5
            c = cls(tx, ty)
            if c in ok:
                out.append(("furniture/bin_steel", tx, ty, float(ground(tx, ty)) + DZ.get(c, 0.06), r.uniform(0, 360), 1.0))
        be = _back_edge(b)
        if be is not None:
            mx, my, nx, ny, L = be
            n = 1 + (1 if r.random() < 0.4 else 0)
            sx, sy = -ny, nx
            for i in range(n):
                cx, cy = mx + nx * 3.2 + sx * (i * 1.8 - 0.9), my + ny * 3.2 + sy * (i * 1.8 - 0.9)
                c = cls(cx, cy)
                if c in ("grass", "yard", "bare", "industrial"):
                    rot = math.degrees(math.atan2(sy, sx)) + r.uniform(-5, 5)
                    out.append(("furniture/container" if r.random() < 0.78 else "furniture/container_green",
                                cx, cy, float(ground(cx, cy)) + DZ.get(c, 0.06), rot, 1.0))
                    if r.random() < 0.5:
                        out.append(("furniture/trashbag", cx + sx * r.uniform(-1.6, 1.6), cy + sy * r.uniform(-1.6, 1.6),
                                    float(ground(cx, cy)) + DZ.get(c, 0.06), r.uniform(0, 360), r.uniform(0.8, 1.1)))
    return [(k, x, y, z, rot, s) for (k, x, y, z, rot, s) in out
            if -1000.5 <= x <= -799.5 and 2799.5 <= y <= 3000.5]