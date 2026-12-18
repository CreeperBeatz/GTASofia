"""c16_07: the Ivan Vazov estate west of Yarlov Veshin: tram along Kraishte, panel slabs
(3, 26, 30, 37, 36, 38, 29), brick blocks, and a strip of old single-storey houses in the
south. What the ground modules do not know: worn gravel desire-lines across the yards,
clotheslines between the old houses, a sandbox and a bench or two by the kindergarten,
and a couple of benches by the tram stop and the post-office entrance on Pravda.
Standalone: nothing is imported from other cell files."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from ks import Mesh, Wall, ground, rng, surfaces, cell_box
from ks import roads as RO

# ---- sizes (m)
PATH_W = 1.1          # half-width of a worn desire-line
CLOT_H = 2.1          # clothesline pole height
SAND = 3.0            # kindergarten sandbox side
FENCE_H = 0.95        # little garden fence

CLOTH = ["#b0a89a", "#8a9aa8", "#a89880", "#9a8a9a", "#b8b0a0", "#7a8a7a"]   # sun-faded sheets
WOOD = "#8a6a4a"


def _z(cell, x, y):
    """Prop height above terrain: pavement level on paved ground, a little above yard/grass."""
    g = surfaces(cell)
    for k in ("pavement", "path_paved", "cycleway"):
        q = g.get(k)
        if q is not None and q.contains(Point(x, y)):
            return ground(x, y) + 0.13
    return ground(x, y) + 0.06


def _track(p0, p1, n=6):
    """A worn desire-line as a shapely strip along p0..p1."""
    return LineString([p0, p1]).buffer(PATH_W, cap_style=2, join_style=2)


def build(cell, m, lod):
    if lod > 1:
        return
    step = 4 if lod == 0 else 8
    r = rng(7, "c16_07")

    # ---- worn gravel desire-lines across the yards --------------------------------
    tracks = [
        # old-house court in the south, between the two houses of Yarlov Veshin 58
        _track((1479, -192), (1492, -186)),
        _track((1487, -189), (1484, -178)),
        # from the tram stop south-east along the school yard, past the playground gate
        _track((1414, -84), (1430, -92)),
        _track((1430, -92), (1444, -98)),
        # between block 16 and Yarlov Veshin, along its west wall
        _track((1540, -150), (1534, -168)),
        _track((1534, -168), (1531, -184)),
        # block 37 / Pravda: from the post-office entrance to the service road
        _track((1428, -48), (1440, -52)),
        # kindergarten yard, Mikhail Bubotinov 31 (open strip south of the building)
        _track((1508.0, -27.6), (1514.0, -29.8)),
    ]
    for t in tracks:
        m.drape("gravel", t, 0.02, step)

    if lod > 0:
        return

    # ---- clotheslines between the old houses (south strip) ------------------------
    for (a, b) in (((1480.5, -191.0), (1490.5, -187.5)), ((1473.0, -184.5), (1481.0, -181.5))):
        za, zb = ground(*a), ground(*b)
        m.tube("metal_dark", [(*a, za), (*a, za + CLOT_H)], 0.035, 5)
        m.tube("metal_dark", [(*b, zb), (*b, zb + CLOT_H)], 0.035, 5)
        m.tube("metal", [(*a, za + CLOT_H), (*b, zb + CLOT_H)], 0.008, 4)
        # a few sheets, never all along the line, always a little different
        L = math.dist(a, b)
        for u in np.arange(0.18, 0.9, 0.16):
            if r.random() < 0.42:
                continue
            p = np.array(a) + (np.array(b) - np.array(a)) * u
            z = za + (zb - za) * u + CLOT_H - 0.05
            wdt, hgt = 0.9 + 0.5 * r.random(), 0.75 + 0.35 * r.random()
            rot = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            m.box("fabric", (p[0], p[1], z - hgt / 2), (wdt, 0.02, hgt), rot, color=r.choice(CLOTH))

    # ---- little fenced garden plots by the old houses ------------------------------
    for (x0, y0, x1, y1) in ((1466.5, -187.5, 1472.5, -183.0), (1494.0, -177.5, 1500.0, -173.0)):
        _picket_fence(m, [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0 + 0.9, y0)], FENCE_H)
        m.drape("soil", sbox(x0 + 0.25, y0 + 0.25, x1 - 0.25, y1 - 0.25), 0.03, 2)

    # ---- kindergarten sandbox (Mikhail Bubotinov 31, yard south of the building) ----
    sx, sy = 1512.5, -29.0
    z = ground(sx, sy)
    m.drape("sand", sbox(sx - SAND / 2, sy - SAND / 2, sx + SAND / 2, sy + SAND / 2), 0.04, 2)
    for u, v, wd, h in ((0, -SAND / 2, SAND, 0.12), (0, SAND / 2, SAND, 0.12), (-SAND / 2, 0, 0.12, SAND), (SAND / 2, 0, 0.12, SAND)):
        m.box("wood", (sx + u, sy + v, z + 0.14), (wd, h, 0.28), color=WOOD)


def _picket_fence(m, pts, h):
    """Low wooden picket fence along an open polyline; the last two points may close a gap (gate)."""
    for p, q in zip(pts[:-1], pts[1:]):
        L = math.dist(p, q)
        if L < 0.4:
            continue
        n = max(2, round(L / 1.4))
        for i in range(n + 1):
            u = i / n
            x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
            m.box("wood", (x, y, ground(x, y) + h / 2), (0.09, 0.09, h), color="#7a5c40")
        for zz in (0.35, h - 0.18):
            m.box("wood", ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, ground(*p) + zz), (L, 0.05, 0.09),
                  math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), color="#8a6a4a")


def place(cell):
    out = []
    z = lambda x, y: _z(cell, x, y)
    # benches: tram stop side of Kraishte, playground east corner, post-office entrance
    for x, y, rot in ((1412.5, -79.5, 118), (1417.5, -80.0, 118), (1448.5, -96.5, 200),
                      (1430.5, -47.6, 340), (1436.0, -49.3, 340)):
        out.append(("furniture/bench_iron", x, y, z(x, y), rot, 0.95))
    out.append(("furniture/bin_steel", 1433.2, -48.4, z(1433.2, -48.4), 0, 1))
    out.append(("furniture/bike_rack", 1424.0, -48.9, z(1424.0, -48.9), 20, 1))
    # kindergarten: a table and a bench in the yard
    for x, y, rot in ((1516.5, -29.5, 250), (1507.5, -29.0, 70)):
        out.append(("furniture/picnic_table", x, y, z(x, y), rot, 0.9))
    out.append(("furniture/bench", 1511.0, -30.6, z(1511.0, -30.6), 160, 0.95))
    return out
