"""Cell c22_09 — the "Lozenets Centre": the National Museum of the Earth and
Man (Национален музей „Земята и хората", бул. Черни връх 4), its forecourt by
the metro, the school playground to the south and the woods to the west.

The museum itself is arch/public; what the shared modules cannot know is its
SETTING, which this file adds around the entrance portal (2651.7, 289.3),
whose outward normal is (0.58, 0.82) — towards the metro station:
- the ring-and-polyhedron sculpture from the forecourt photos, on a plinth;
- clipped hedges flanking the entrance walk, with a gap where it crosses;
- soil discs for the flower beds (the grass module plants nothing there);
- two park lamps and two benches facing the museum;
- the three mapped billboards, turned to the nearest street;
- benches by the school playground.

The vending machines mapped at the metro plaza stand inside the traffic lane
and are left to the data; nothing here duplicates the auto-placed benches,
bins, lamps or playground equipment. Metres, z up.
"""
import math

import shapely
from shapely.geometry import Point, box

from ks import D, ground, kit, rng, surfaces
import ks.roads as R

# ---- constants -------------------------------------------------------------
PORTAL = (2651.7, 289.3)        # museum entrance door, on the NE facade
NORMAL = (0.58, 0.82)           # outward from that facade, towards the metro
TANGENT = (0.82, -0.57)         # along the facade
MUSEUM_C = (2623.0, 250.0)      # building centre, benches face it

WALK_HALF = 3.2                 # half width of the entrance walk, m
HEDGE_H = 1.0
SCULPT_R = 1.15                 # ring radius
BILL_W, BILL_H = 3.4, 2.2       # billboard panel


def _sur(cell):
    c = _sur.__dict__.setdefault("c." + cell, {})
    if "sf" not in c:
        sf = surfaces(cell)
        for g in sf.values():
            shapely.prepare(g)
        near = box(*D.cells[cell]["bounds"]).buffer(30)
        c["sf"] = sf
        c["hs"] = shapely.union_all([b.poly() for b in D.buildings
                                     if b.poly().intersects(near)])
        shapely.prepare(c["hs"])
    return c["sf"], c["hs"]


def _cls(sf, x, y):
    for k, g in sf.items():
        if g.contains(Point(x, y)):
            return k
    return None


def _z_of(sf, x, y):
    dz = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
          "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
          "playground": 0.06, "flowerbed": 0.06}
    return ground(x, y) + dz.get(_cls(sf, x, y) or "", 0.02)


def _ok(sf, hs, x, y, r=0.0, lane=0.8):
    """clear of traffic lanes and building footprints?"""
    if R.in_lane(x, y, lane):
        return False
    if hs is None:
        return True
    if r > 0 and hs.contains(Point(x, y).buffer(r)):
        return False
    if hs.contains(Point(x, y)):
        return False
    return True


def _pt(s, v=0.0):
    """point s metres out of the portal along the normal, v along the tangent"""
    return (PORTAL[0] + NORMAL[0] * s + TANGENT[0] * v,
            PORTAL[1] + NORMAL[1] * s + TANGENT[1] * v)


def build(cell, m, lod):
    if lod != 0:
        return
    sf, hs = _sur(cell)

    # -- sculpture on the forecourt, beside the walk ---------------------------
    sx, sy = _pt(9.0, -6.0)
    if _ok(sf, hs, sx, sy, 2.0):
        _sculpture(m, sx, sy)

    # -- hedges flanking the entrance walk ------------------------------------
    for side in (-1, 1):
        P = []
        for s in [2.0 + 1.8 * k for k in range(6)]:
            x, y = _pt(s, side * WALK_HALF)
            if not _ok(sf, hs, x, y, 0.5):
                if len(P) >= 2:
                    kit.hedge(m, P, [ground(a, b) for a, b in P], HEDGE_H, 0,
                              rng(cell, "hedge", side))
                P = []
                continue
            P.append((x, y))
        if len(P) >= 2:
            kit.hedge(m, P, [ground(a, b) for a, b in P], HEDGE_H, 0,
                      rng(cell, "hedge", side))

    # -- flower beds: soil discs, shrubs come from place() ---------------------
    for (s, v, rr) in ((6.0, 5.5, 1.5), (13.0, -1.5, 1.8), (3.0, -6.0, 1.3)):
        x, y = _pt(s, v)
        if not _ok(sf, hs, x, y, rr):
            continue
        ring = [(x + rr * math.cos(a * math.pi / 9), y + rr * math.sin(a * math.pi / 9))
                for a in range(18)]
        m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + 0.05)

    # -- billboards from the map points ---------------------------------------
    for p in D.points.get("billboard", ()):
        if p.get("cell") != cell:
            continue
        x, y = p["x"], p["y"]
        if not _ok(sf, hs, x, y, 1.0, 1.2):
            continue
        yaw = _road_yaw(x, y)
        _billboard(m, x, y, yaw, rng(x * 13 + y * 7, "bill"))


def _road_yaw(x, y):
    """direction (deg) from (x, y) to the nearest road point"""
    best, ang = 1e9, 0.0
    for r in D.roads:
        for (px, py) in r["pts"][::4]:
            d = math.hypot(px - x, py - y)
            if d < best:
                best = d
                ang = math.degrees(math.atan2(py - y, px - x))
    return ang


def _sculpture(m, x, y):
    """steel ring with a rotated cube inside, on a stone plinth (forecourt photos)"""
    z = ground(x, y)
    m.box("stone", (x, y, z + 0.22), (1.7, 1.7, 0.44), color="#b5b0a2")
    yaw = math.atan2(NORMAL[1], NORMAL[0])
    ca, sa = math.cos(yaw), math.sin(yaw)
    cz = z + 0.44 + SCULPT_R + 0.15
    ring = []
    for k in range(25):
        a = k / 24 * 2 * math.pi
        u, v = SCULPT_R * math.cos(a), SCULPT_R * math.sin(a)
        ring.append((x + ca * u, y + sa * u, cz + v))
    m.tube("metal_dark", ring, 0.075, 8, "#4a4d50")
    m.box("metal_dark", (x, y, cz), (0.92, 0.92, 0.92),
          math.degrees(yaw) + 45, color="#565a5e")


def _billboard(m, x, y, yaw, r):
    """two posts and a double-sided panel facing the street"""
    z = ground(x, y)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for s in (-1.4, 1.4):
        px, py = x + sa * s, y - ca * s
        if not _ok(None, None, px, py, 0, 0.4):
            continue
        m.tube("metal", [(px, py, z - 0.1), (px, py, z + 2.7)], 0.07, 6, "#6e7274")
    col = r.choice(["#8a4a3c", "#4a6a7c", "#7c7460", "#5c6e52", "#9a8f7c"])
    zc = z + 2.7 + BILL_H / 2 - 0.15
    m.box("metal_dark", (x, y, zc), (BILL_W + 0.1, 0.16, BILL_H + 0.1), yaw,
          color="#5a5e61")
    for sgn, c in ((1, col), (-1, "#6e6a60")):
        off = sgn * 0.11                     # 3 cm clear of the frame box
        q = []
        for u, v in ((-BILL_W / 2, -BILL_H / 2), (BILL_W / 2, -BILL_H / 2),
                     (BILL_W / 2, BILL_H / 2), (-BILL_W / 2, BILL_H / 2)):
            q.append((x + ca * u - sa * off, y + sa * u + ca * off, zc + v))
        if sgn > 0:
            m.quad("flat", q[0], q[1], q[2], q[3], c)
        else:
            m.quad("flat", q[3], q[2], q[1], q[0], c)


def place(cell):
    """Lamps, benches and shrubs around the museum forecourt and the playground."""
    sf, hs = _sur(cell)
    out = []

    # park lamps flanking the entrance walk
    for side in (-1, 1):
        x, y = _pt(4.5, side * (WALK_HALF + 0.6))
        if _ok(sf, hs, x, y, 0.4):
            out.append(("lights/lamp_park", x, y, _z_of(sf, x, y), 0, 1.0))

    # benches facing the museum
    for side in (-1, 1):
        x, y = _pt(6.5, side * (WALK_HALF + 1.2))
        if _ok(sf, hs, x, y, 0.4):
            rot = math.degrees(math.atan2(MUSEUM_C[1] - y, MUSEUM_C[0] - x))
            out.append(("furniture/bench_iron", x, y, _z_of(sf, x, y), rot, 1.0))

    # shrubs in the flower beds
    for (s, v) in ((6.0, 5.5), (13.0, -1.5), (3.0, -6.0)):
        x, y = _pt(s, v)
        if _ok(sf, hs, x, y, 0.3):
            out.append(("trees/shrub", x, y, _z_of(sf, x, y),
                        rng(x * 3 + y, "yaw").uniform(0, 360), 1.0))

    # benches by the school playground, facing it
    for (x, y) in ((2651.0, 216.0), (2678.5, 236.5)):
        if _ok(sf, hs, x, y, 0.4):
            rot = math.degrees(math.atan2(225.0 - y, 2664.0 - x))
            out.append(("furniture/bench", x, y, _z_of(sf, x, y), rot, 1.0))
    return iter(out)