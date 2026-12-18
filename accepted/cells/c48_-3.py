"""c48_-3: the hotel B1 City on Боян Дамянов and a construction site behind it,
a big grass plot with the mapped car park at the north. The hotel gets a paved
forecourt with two soil flower beds, benches and bins on the pavement; a trodden
line from the car park across the grass to the hotel door."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "steps")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "path_unpaved": .02,
       "grass": .06, "wood": .06, "yard": .06, "playground": .06, "pitch": .06, "flowerbed": .06}
HOTEL = "w904439265"
OFFICE = "r9265749"


def cls_at(sf, x, y):
    pt = Point(x, y)
    for k in _BLOCK:
        g = sf.get(k)
        if g is not None and shapely.covers(g, pt): return k
    for k, g in sf.items():
        if k in _BLOCK: continue
        if g is not None and shapely.covers(g, pt): return k
    return None


def z_at(sf, x, y):
    return float(ground(x, y)) + _DZ.get(cls_at(sf, x, y), 0.0)


def door_point(b):
    """(x, y, normal_deg) just outside the most road-facing wall."""
    best = None
    for i, e in enumerate(b.edges or []):
        if e.get("party", 0) > .5: continue
        p = b.ring[i]; q = b.ring[(i + 1) % len(b.ring)]
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        nx, ny = e["normal"]
        rd = e.get("road_dist", 99)
        if best is None or rd < best[0]: best = (rd, mid[0] + nx * 1.6, mid[1] + ny * 1.6, math.degrees(math.atan2(ny, nx)), mid, (q[0] - p[0], q[1] - p[1]))
    if best is None: return b.centre[0], b.centre[1], 0.0, None, None
    return best[1], best[2], best[3], best[4], best[5]


def worn_path(m, sf, r, a, b, width=2.0, mat="gravel", dz=0.02, jit=0.7,
              ok=("industrial", "yard", "grass", "bare", "pavement", "path_paved")):
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    if d < 3 or d > 95: return
    n = max(2, int(d / 4))
    pts = []
    for i in range(n + 1):
        t = i / n
        jx, jy = (r.uniform(-jit, jit), r.uniform(-jit, jit)) if 0 < i < n else (0, 0)
        pts.append((a[0] + (b[0] - a[0]) * t + jx, a[1] + (b[1] - a[1]) * t + jy))
    run = []
    for p in list(pts) + [None]:
        if p is not None and cls_at(sf, *p) in ok:
            run.append(p)
        else:
            if len(run) > 1: m.drape(mat, LineString(run).buffer(width / 2), dz, 2.0)
            run = [p] if (p is not None and cls_at(sf, *p) in ok) else []


def _ccw(ring):
    a = sum(ring[i][0] * ring[(i + 1) % len(ring)][1] - ring[(i + 1) % len(ring)][0] * ring[i][1] for i in range(len(ring)))
    return ring if a > 0 else ring[::-1]


def pave_union(sf):
    g = [sf[k] for k in ("pavement", "path_paved") if sf.get(k) is not None]
    u = shapely.union_all(g) if g else Polygon()
    if u.is_empty:
        g = [sf[k] for k in ("carriageway",) if sf.get(k) is not None]
        u = shapely.union_all(g) if g else Polygon()
    return u


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell); r = rng(cell, "a9h")
    b = D.by_id[HOTEL]
    ax, ay, ang, mid, dv = door_point(b)
    U = pave_union(sf)
    if U.is_empty or mid is None: return
    a = math.radians(ang)
    nx, ny = math.cos(a), math.sin(a); tx, ty = -ny, nx
    L = math.hypot(*dv) or 1.0; tx, ty = dv[0] / L, dv[1] / L
    # two tended planters flanking the hotel door, kerb ring + soil (on the pavement)
    for side in (1, -1):
        cx, cy = ax + nx * 2.6 + tx * side * 5.2, ay + ny * 2.6 + ty * side * 5.2
        if cls_at(sf, cx, cy) not in ("pavement", "path_paved", "grass", "yard"): continue
        z = z_at(sf, cx, cy)
        ux, uy = tx, ty; vx, vy = nx, ny
        ring = [(cx - ux * 1.9 - vx * .8, cy - uy * 1.9 - vy * .8), (cx + ux * 1.9 - vx * .8, cy + uy * 1.9 - vy * .8),
                (cx + ux * 1.9 + vx * .8, cy + uy * 1.9 + vy * .8), (cx - ux * 1.9 + vx * .8, cy - uy * 1.9 + vy * .8)]
        if any(R.in_lane(px, py, .4) for px, py in ring): continue
        inner = [(cx - ux * 1.7 - vx * .6, cy - uy * 1.7 - vy * .6), (cx + ux * 1.7 - vx * .6, cy + uy * 1.7 - vy * .6),
                 (cx + ux * 1.7 + vx * .6, cy + uy * 1.7 + vy * .6), (cx - ux * 1.7 + vx * .6, cy - uy * 1.7 + vy * .6)]
        m.prism("kerb", _ccw(ring), z - .15, z + .22, [_ccw(inner)], color="#a5a199", top_color="#9b968c")
        m.polygon("soil", _ccw(inner), z + .10, color="#6b5a44")
    # trodden line from the mapped car park to the hotel door
    pk = sf.get("parking")
    if pk is not None and not pk.is_empty:
        pc = pk.centroid
        worn_path(m, sf, r, (pc.x, pc.y), (ax, ay), 1.8, jit=1.2)
    # paved court in the light well of the big office block (registered to c49_-3 but the
    # hole hangs over here); clipped to this cell so the check stays happy
    bo = D.by_id.get(OFFICE)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    cbox = shapely.box(x0 - 1.5, y0 - 1.5, x1 + 1.5, y1 + 1.5)
    for h in (bo.holes or []) if bo else []:
        hp = Polygon(h)
        if hp.area < 40: continue
        cp = hp.intersection(cbox)
        if cp.is_empty or cp.area < 10: continue
        m.drape("paving", cp, 0.13, 2.0)


def place(cell):
    sf = surfaces(cell); r = rng(cell, "a9hp")
    b = D.by_id[HOTEL]
    ax, ay, ang, mid, dv = door_point(b)
    a = math.radians(ang)
    nx, ny = math.cos(a), math.sin(a)
    L = math.hypot(*dv) or 1.0; tx, ty = dv[0] / L, dv[1] / L
    out = []
    for side in (1, -1):
        bx, by = ax + nx * 3.2 + tx * side * 9.0, ay + ny * 3.2 + ty * side * 9.0
        if cls_at(sf, bx, by) in ("pavement", "path_paved") and not R.in_lane(bx, by, .6):
            out.append(("furniture/bench", bx, by, z_at(sf, bx, by), ang, 1.0))
    bx, by = ax + nx * 2.6 + tx * 5.5, ay + ny * 2.6 + ty * 5.5
    if cls_at(sf, bx, by) not in (None, "building", "carriageway"):
        out.append(("furniture/bin_steel", bx, by, z_at(sf, bx, by), ang, 1.0))
    bx, by = ax + nx * 4.5 - tx * 12.0, ay + ny * 4.5 - ty * 12.0
    if cls_at(sf, bx, by) not in (None, "building", "carriageway"):
        out.append(("furniture/bike_rack", bx, by, z_at(sf, bx, by), ang, 1.0))
    return out