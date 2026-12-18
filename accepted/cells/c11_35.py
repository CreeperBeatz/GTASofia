"""c11_35 - Nadezhda 1, bl. 113 front + the school yard, the two 16-storey towers
and the small old-house cluster between them.

Place details the shared modules leave empty:
  - worn dirt paths from the stairwell doors, around the school pitches,
    from the school front to the crossing and from the tower to the cafes
  - clothes lines by the garage row and among the little houses
  - a transformer cabinet (TP) east of tower 184117473
  - benches under the trees and by the pitches; bike racks at the school front
All geometry is deterministic (rng(cell, topic)); nothing stands in a traffic lane.
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point
from shapely.ops import unary_union, nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as RD

CELL = "c11_35"
X0, Y0, X1, Y1 = 400, 5400, 600, 5600

# ------------------------------------------------------------------ helpers
SOIL_TINT = ("#a0b8cc", "#94aac0", "#acc4d8")     # cool tints, as ground/terrain.py uses for soil
PAVE = ("pavement", "path_paved", "path_unpaved")


def _allowed(sf):
    """Open ground a worn path may cross: grass / yard / bare, away from the walls."""
    parts = [sf[k] for k in ("grass", "yard", "bare") if sf.get(k) is not None and not sf[k].is_empty]
    if not parts:
        return None
    a = unary_union(parts)
    b = sf.get("building")
    if b is not None and not b.is_empty:
        a = a.difference(b.buffer(1.4))
    return a


def _in_cell(x, y, m=1.5):
    return X0 + m < x < X1 - m and Y0 + m < y < Y1 - m


def _worn(m, pts, allowed, r, w=0.85, avoid=None):
    """A worn earth path along pts: only the runs on open ground are drawn."""
    line = LineString(pts)
    if line.length < 4:
        return
    if avoid is not None and not avoid.is_empty and line.intersects(avoid):
        return
    n = max(2, int(line.length / 1.2))
    runs, cur = [], []
    for i in range(n + 1):
        p = line.interpolate(i / n, normalized=True)
        if allowed.contains(p) and not RD.in_lane(p.x, p.y, 0.4) and _in_cell(p.x, p.y, 0.5):
            cur.append((p.x, p.y))
        else:
            if len(cur) > 2:
                runs.append(cur)
            cur = []
    if len(cur) > 2:
        runs.append(cur)
    for run in runs:
        g = LineString(run).buffer(w * r.uniform(0.8, 1.3), cap_style=2).intersection(allowed)
        if g.is_empty or g.area < 2.5:
            continue
        m.drape("soil", g, 0.075, 2.0, r.choice(SOIL_TINT))


def _door_paths(m, sf, allowed, r):
    """From every mapped staircase door 2 m out to the nearest paved ground,
    but only when the line does not cross a building."""
    bld = sf.get("building")
    pave = None
    if any(sf.get(k) is not None and not sf[k].is_empty for k in PAVE):
        pave = unary_union([sf[k] for k in PAVE if sf.get(k) is not None and not sf[k].is_empty])
    if pave is None:
        return
    for b in D.in_cell("buildings", CELL):
        ents = b.get("entrances") or []
        if not ents:
            continue
        ring = b["ring"]
        for e in ents:
            if r.random() < 0.3:
                continue
            i = e.get("edge")
            if i is None or i >= len(ring):
                continue
            p0, p1 = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(p0, p1)
            if not (0 < e.get("at", 0) < L):
                continue
            t = e["at"] / L
            x = p0[0] + (p1[0] - p0[0]) * t
            y = p0[1] + (p1[1] - p0[1]) * t
            n = (b.get("edges") or [{}]*99)[i].get("normal") or (0, 0)
            sx, sy = x + n[0] * 2.2, y + n[1] * 2.2
            if not _in_cell(sx, sy):
                continue
            q = nearest_points(Point(sx, sy), pave)[1]
            d = math.dist((sx, sy), (q.x, q.y))
            if d > 55 or d < 2:
                continue
            # a lazy S: push the middle sideways a little
            dx, dy = q.x - sx, q.y - sy
            L2 = math.hypot(dx, dy) or 1.0
            px, py = -dy / L2, dx / L2
            off = r.uniform(-2.5, 2.5)
            mx, my = sx + dx * 0.5 + px * off, sy + dy * 0.5 + py * off
            _worn(m, [(sx, sy), (mx, my), (q.x, q.y)], allowed, r, w=r.uniform(0.7, 1.0), avoid=bld)


def _clothesline(m, p, q, r, sag=0.28, n_cloth=3):
    """Two poles with a sagging wire and a few pieces of laundry between them."""
    zp, zq = float(ground(*p)), float(ground(*q))
    h = 2.3
    for (x, y, z) in (p + (zp,), q + (zq,)):
        m.tube("metal_dark", [(x, y, z - 0.05), (x, y, z + h)], 0.045, 5, "#6f6a60")
    CLOTH = ["#d8d4c8", "#c8ccd2", "#b0563e", "#5f7465", "#d9c9a8", "#8a93a0"]
    pts = []
    for i in range(6):
        t = i / 5.0
        x = p[0] + (q[0] - p[0]) * t
        y = p[1] + (q[1] - p[1]) * t
        z = zp + (zq - zp) * t + h - sag * math.sin(math.pi * t)
        pts.append((x, y, z))
    m.tube("metal_dark", pts, 0.012, 3, "#4a4741", caps=False)
    for k in range(n_cloth):
        t = r.uniform(0.15, 0.85)
        i = min(4, int(t * 5))
        x = p[0] + (q[0] - p[0]) * t
        y = p[1] + (q[1] - p[1]) * t
        z = zp + (zq - zp) * t + h - sag * math.sin(math.pi * t)
        w = r.uniform(0.5, 0.75)
        hgt = r.uniform(0.6, 0.85)
        col = r.choice(CLOTH)
        ax, ay = (q[0] - p[0]), (q[1] - p[1])
        L = math.hypot(ax, ay) or 1.0
        ux, uy = ax / L * w / 2, ay / L * w / 2
        m.quad("fabric", (x - ux, y - uy, z - 0.03), (x + ux, y + uy, z - 0.03),
               (x + ux, y + uy, z - hgt), (x - ux, y - uy, z - hgt), col)


def _transformer(m, x, y, rot, sf):
    """A grey TP cabinet on a concrete pad."""
    z = float(ground(x, y))
    m.box("concrete", (x, y, z + 0.07), (1.7, 1.2, 0.14), rot, "#9a968c")
    m.box("metal", (x, y, z + 0.14 + 0.75), (1.35, 0.85, 1.5), rot, "#78807a")
    # door seam + vent
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    fx, fy = x + ca * 0.43, y + sa * 0.43
    m.quad("metal_dark", (fx - sa * 0.55, fy + ca * 0.55, z + 0.3), (fx + sa * 0.55, fy - ca * 0.55, z + 0.3),
           (fx + sa * 0.55, fy - ca * 0.55, z + 1.5), (fx - sa * 0.55, fy + ca * 0.55, z + 1.5), "#5c625e")


def _spot(sf, x, y):
    """First open standing spot near (x, y) within 6 m, off the lanes."""
    if sf is None:
        return None
    for rad in (0.0, 2.0, 4.0, 6.0):
        for a in range(0 if rad == 0 else 8):
            import math as _m
            ang = a * _m.pi / 4
            xx = x + rad * _m.cos(ang)
            yy = y + rad * _m.sin(ang)
            pt = Point(xx, yy)
            for k in ("building", "cut", "carriageway", "tram_bed", "water", "pavement", "path_paved", "parking", "pitch", "playground", "steps", "cycleway"):
                g = sf.get(k)
                if g is not None and shapely.covers(g, pt):
                    break
            else:
                if not RD.in_lane(xx, yy, 0.5) and _in_cell(xx, yy):
                    return xx, yy
    return None


# ------------------------------------------------------------------ build
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(CELL, "yard")
    sf = surfaces(CELL)
    allowed = _allowed(sf)
    if allowed is None:
        return

    # worn paths from the staircase doors (bl.113 staircases, both towers)
    _door_paths(m, sf, allowed, r)

    # hand-laid connectors: school yard, pitches, tower front, village cluster
    hand = [
        [(413, 5551), (430, 5548), (446, 5550)],        # along the pitch south edge
        [(462, 5549), (478, 5547), (494, 5549)],        # school front
        [(512, 5549), (528, 5552), (544, 5556)],        # school -> crossing 548,5558
        [(556, 5527), (561, 5540), (565, 5551)],        # tower 184117473 -> cafes
        [(420, 5417), (421, 5431), (424, 5445)],        # bl.113 front -> north, into the grass
        [(540, 5444), (549, 5435), (556, 5428)],        # houses -> the south parking
    ]
    bld = sf.get("building")
    for pts in hand:
        _worn(m, pts, allowed, r, w=0.9, avoid=bld)

    # clothes lines by the garage row and among the little houses
    for p, q in (((447, 5492), (452, 5495)), ((508, 5471), (515, 5473))):
        if all(_in_cell(x, y) for x, y in (p, q)):
            _clothesline(m, p, q, r, n_cloth=r.choice((2, 3, 3, 4)))

    # transformer cabinet east of tower 184117473, out of the way
    s = _spot(sf, 560, 5522)
    if s:
        _transformer(m, s[0], s[1], 20.0, sf)


# ------------------------------------------------------------------ props
def place(cell):
    r = rng(CELL, "props")
    sf = surfaces(CELL)
    # benches under the courtyard trees (mapped grass only: the surface is then known)
    trees = [p for p in D.points.get("tree", ()) if p.get("cell") == CELL]
    n = 0
    for p in trees:
        x, y = p["x"], p["y"]
        if not _in_cell(x, y, 3):
            continue
        pt = Point(x, y)
        g = sf.get("grass")
        if g is None or not shapely.covers(g, pt):
            continue
        if r.random() > 0.34 or n >= 3:
            continue
        a = r.uniform(0, 2 * math.pi)
        bx, by = x + 3.0 * math.cos(a), y + 3.0 * math.sin(a)
        if RD.in_lane(bx, by, 0.6):
            continue
        q = Point(bx, by)
        bad = False
        for k in ("building", "cut", "carriageway", "path_paved", "parking", "pitch", "playground", "water", "steps"):
            gg = sf.get(k)
            if gg is not None and shapely.covers(gg, q):
                bad = True
        if bad:
            continue
        n += 1
        yield "furniture/bench", bx, by, float(ground(bx, by)) + 0.06, math.degrees(a) + 180.0, r.uniform(0.92, 1.05)
    # benches by the pitches; bike racks at the school front
    for x, y, rot in ((446, 5553, 180.0),):
        yield "furniture/bench", x, y, float(ground(x, y)) + 0.06, rot, r.uniform(0.95, 1.0)
    for x, y in ((490, 5551), (496, 5551)):
        yield "furniture/bike_rack", x, y, float(ground(x, y)) + 0.02, 90.0, 1.0