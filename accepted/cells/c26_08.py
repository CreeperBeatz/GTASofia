"""c26_08 - the Lozenets garden quarter of the 1950s-70s: low brick blocks in rows with deep courtyards.

Hand-made detail the modules do not draw:
  * clotheslines with a bit of laundry in the courtyards between the block rows,
  * two transformer huts on the courtyard grass,
  * worn dirt paths from the streets into the courtyards,
  * benches and bins along the pavements of Бряст, Вишнева, Св. Наум and the Смирненски side (none are mapped here).
Standalone file: no imports from other gen/cells files.
"""
import math

import shapely
from shapely.geometry import Point

from ks import D, ground, rng, surfaces

# ----------------------------------------------------------------- courtyards
# clotheslines: x, y, angle of the line (deg, roughly across the courtyard), length
LINES = (
    (3440.0, 70.0, 100.0, 7.0), (3460.0, 85.0, 100.0, 7.0), (3495.0, 90.0, 100.0, 7.0),
    (3435.0, 155.0, 100.0, 7.0), (3465.0, 175.0, 100.0, 7.0), (3525.0, 155.0, 100.0, 7.0),
)
POLE_H, WIRE_H, SAG, WIRE_R = 2.15, 2.02, 0.22, 0.012
CLOTH_COLS = ("#b9c0c6", "#c9b8a8", "#9aa8b5", "#b5aa96", "#a8b5a0", "#c4c0b4")

HUTS = ((3470.0, 72.0, 20.0), (3457.0, 163.0, -10.0))    # x, y, rotation
HUT = (1.4, 1.0, 2.0)                                    # w, d, h

PATHS = (
    ((3444.0, 62.0), (3449.0, 72.0), (3453.0, 80.0)),
    ((3478.0, 80.0), (3486.0, 90.0), (3492.0, 98.0)),
    ((3437.0, 152.0), (3444.0, 162.0), (3450.0, 170.0)),
)
PATH_W, PATH_DZ = 1.1, 0.09


def _in_lane(x, y, margin=.4):
    from ks import roads as RO
    return RO.in_lane(x, y, margin)


def _clothesline(m, x, y, ang, length, r):
    a = math.radians(ang)
    d = (math.cos(a), math.sin(a))
    p1 = (x - d[0] * length / 2, y - d[1] * length / 2)
    p2 = (x + d[0] * length / 2, y + d[1] * length / 2)
    z1, z2 = float(ground(*p1)), float(ground(*p2))
    for (px, py), pz in ((p1, z1), (p2, z2)):
        m.tube("wood", [(px, py, pz - 0.15), (px, py, pz + POLE_H)], 0.05, sides=5, color="#6f5f4a")
    n = 5
    wire = []
    for i in range(n):
        t = i / (n - 1)
        wx = p1[0] + (p2[0] - p1[0]) * t; wy = p1[1] + (p2[1] - p1[1]) * t
        wz = z1 + (z2 - z1) * t + WIRE_H - SAG * math.sin(math.pi * t)
        wire.append((wx, wy, wz))
    m.tube("metal_dark", wire, WIRE_R, sides=4)
    for t in (0.22, 0.48, 0.74):                          # a bit of laundry
        if r.random() < 0.35:
            continue
        i = 1 + int(t * (n - 2))
        (x0, y0, z0), (x1, y1, z1) = wire[i], wire[i + 1]
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2 - 0.02
        w = 0.5 + r.uniform(-0.06, 0.06); h = 0.62 + r.uniform(-0.08, 0.08)
        col = CLOTH_COLS[r.randrange(len(CLOTH_COLS))]
        ux, uy = (x1 - x0), (y1 - y0); L = math.hypot(ux, uy) or 1
        ux, uy = ux / L * w / 2, uy / L * w / 2
        m.tri("fabric", [(cx - ux, cy - uy, cz), (cx + ux, cy + uy, cz), (cx + ux * 0.7, cy + uy * 0.7, cz - h)], color=col)
        m.tri("fabric", [(cx + ux, cy + uy, cz), (cx - ux, cy - uy, cz), (cx - ux * 0.7, cy - uy * 0.7, cz - h)], color=col)


def _hut(m, x, y, rot):
    w, d, h = HUT
    a = math.radians(rot)
    u = (math.cos(a), math.sin(a)); n = (-u[1], u[0])
    z0 = float(ground(x, y)) - 0.1
    P = lambda uu, nn, zz: (x + u[0] * uu + n[0] * nn, y + u[1] * uu + n[1] * nn, zz)
    hw, hd = w / 2, d / 2
    corners = [P(-hw, -hd, z0), P(hw, -hd, z0), P(hw, hd, z0), P(-hw, hd, z0)]
    tops = [P(-hw, -hd, z0 + h), P(hw, -hd, z0 + h), P(hw, hd, z0 + h), P(-hw, hd, z0 + h)]
    for i in range(4):
        j = (i + 1) % 4
        m.quad("concrete", corners[i], corners[j], tops[j], tops[i], "#b3afa2")
    m.quad("concrete", tops[3], tops[2], tops[1], tops[0], "#a9a598")               # roof slab
    m.quad("concrete", P(-hw - 0.1, -hd - 0.1, z0 + h + 0.09), P(hw + 0.1, -hd - 0.1, z0 + h + 0.09),
           P(hw + 0.1, hd + 0.1, z0 + h + 0.09), P(-hw - 0.1, hd + 0.1, z0 + h + 0.09), "#9d998c")
    m.quad("metal_dark", P(-0.35, hd + 0.01, z0 + 1.1), P(0.35, hd + 0.01, z0 + 1.1),
           P(0.35, hd + 0.01, z0 + 1.7), P(-0.35, hd + 0.01, z0 + 1.7))             # vent grille


def build(cell, m, lod):
    sf = surfaces(cell)
    clear = shapely.union_all([sf.get(k) for k in ("grass", "yard", "bare")] if any(sf.get(k) for k in ("grass", "yard", "bare")) else [shapely.Point(0, 0)])
    houses = sf.get("building")
    r = rng(cell, "detail")

    for x, y, ang, length in LINES:
        if any(houses and houses.buffer(-0.8).contains(Point(*p)) for p in
               ((x - math.cos(math.radians(ang)) * length / 2, y - math.sin(math.radians(ang)) * length / 2),
                (x + math.cos(math.radians(ang)) * length / 2, y + math.sin(math.radians(ang)) * length / 2))):
            continue
        if _in_lane(x, y):
            continue
        _clothesline(m, x, y, ang, length, r)

    for x, y, rot in HUTS:
        if _in_lane(x, y, 0.8) or (houses and houses.buffer(-0.5).contains(Point(x, y))):
            continue
        _hut(m, x, y, rot)

    for pts in PATHS:
        m.ribbon("soil", pts, PATH_W, lambda xs, ys: ground(xs, ys) + PATH_DZ, color="#c9bda6")


# ----------------------------------------------------------------- street furniture
# streets inside the cell: polylines used to walk benches/bins onto the pavement
STREETS = (
    ((3370.0, 88.0), (3497.0, 123.0), (3572.0, 146.0)),        # Бряст
    ((3428.0, 31.0), (3515.0, 52.0), (3600.0, 72.0)),          # Вишнева
    ((3571.7, 146.4), (3582.4, 124.9), (3594.0, 101.0)),       # бул. Хр. Смирненски (cell part)
    ((3425.0, 27.0), (3398.0, 38.0), (3379.0, 44.0)),          # Св. Наум (corner)
)
BENCH_STEP, BIN_STEP = 27.0, 60.0


def _walk(pts, step):
    """points every `step` m along the polyline, with the direction angle"""
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L < 1:
            continue
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        for s in range(int(L / step) + 1):
            t = s * step + (step / 2 if i else 0)
            if t > L:
                break
            yield (x0 + ux * t, y0 + uy * t), math.degrees(math.atan2(uy, ux))


def _pavement_pt(walk, x, y, ang, side, back=0.0):
    """nearest point on a pavement, `back` m further from the road, within 10 m across"""
    a = math.radians(ang)
    for s in (2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0, 9.0, 10.0):
        bx, by = x - math.sin(a) * (s + back) * side, y + math.cos(a) * (s + back) * side
        if walk.contains(Point(bx, by)) and not _in_lane(bx, by, 0.25):
            return bx, by
    return None


def place(cell):
    sf = surfaces(cell)
    walk = shapely.union_all([sf[k] for k in ("pavement", "path_paved") if k in sf])
    r = rng(cell, "street-furniture")
    taken = []
    for pts in STREETS:
        for (x, y), ang in _walk(pts, BENCH_STEP):
            for side in (1, -1):
                q = _pavement_pt(walk, x, y, ang, side)
                if q is None or any(math.hypot(q[0] - tx, q[1] - ty) < 24 for tx, ty in taken):
                    continue
                taken.append(q)
                bx, by = q
                name = "bench" if r.random() < 0.5 else "bench_iron"
                rot = math.degrees(math.atan2(y - by, x - bx)) + r.uniform(-5, 5)   # faces the road
                yield "furniture/" + name, bx, by, float(ground(bx, by)) + 0.13, rot, 0.95 + 0.1 * r.random()
        for (x, y), ang in _walk(pts, BIN_STEP):
            a = math.radians(ang)
            for side in (1, -1):
                q = _pavement_pt(walk, x + math.cos(a) * 2.5, y + math.sin(a) * 2.5, ang, side, back=-1.2)
                if q is None:
                    continue
                bx, by = q
                name = "bin_steel" if r.random() < 0.5 else "bin_stone"
                yield "furniture/" + name, bx, by, float(ground(bx, by)) + 0.13, r.uniform(0, 360), 1.0
                break