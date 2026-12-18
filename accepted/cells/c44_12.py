"""c44_12: towers бл.26/27/30 + бл.27А, kindergarten on Александър Момчев, brick flats on Мъдрен.
Courtyards get worn dirt paths, entrance landings, benches and bins; the kindergarten gets a
fenced yard with a sandbox and play equipment."""
import math
from shapely.geometry import Point, Polygon, LineString, box as SBox
from shapely import affinity
from ks import D, ground, rng, surfaces
from ks.data import cell_box
from ks import roads as R

# ---- sizes (m) ------------------------------------------------------------------
POST, RAIL_R, PICKET_R = .07, .014, .016
FENCE_H = 1.8          # kindergarten panel fence
PLINTH_H = .5
SANDBOX = (2.6, 1.8, .35)
LAND_L, LAND_W = 5.0, 2.2      # entrance landing
PATH_W, PATH_L = 1.8, 9.0      # worn dirt path from the landing
CLOTH = ["#aebdca", "#b9ab94", "#8e9aa6", "#a3ab9c", "#c0b9aa", "#96a0ad"]


def _rot_rect(cx, cy, l, w, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return Polygon([(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
                    for dx, dy in [(-l / 2, -w / 2), (l / 2, -w / 2), (l / 2, w / 2), (-l / 2, w / 2)]])


_SURF = {}


def _surf(x, y):
    if not _SURF:
        _SURF.update(surfaces(_CELL))
    for k, g in _SURF.items():
        if g.contains(Point(x, y)):
            return k
    return ""


def _z(x, y):
    g = ground(x, y)
    return g + .13 if _surf(x, y) == "pavement" else g


def _samples(pts, closed, step=2.4):
    line = LineString(list(pts) + ([pts[0]] if closed else []))
    total = line.length
    out, s = [], 0.0
    while s < total:
        out.append(line.interpolate(s))
        s += step
    out.append(line.interpolate(total))
    return [(p.x, p.y) for p in out]


def _panel_fence(m, pts, closed=True, color=None, r=None):
    """yard fence: concrete posts + two steel rails + vertical pickets (see-through)"""
    smp = _samples(pts, closed, 2.5)
    for x, y in smp:
        z0 = ground(x, y)
        m.box("plaster", (x, y, z0 + FENCE_H / 2), (POST, POST, FENCE_H), rot=0, color="#9b9891")
    for i in range(len(smp) - 1):
        x0, y0 = smp[i]; x1, y1 = smp[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        z0 = ground(x0, y0)
        for zz in (FENCE_H * .35, FENCE_H * .95):
            m.tube("metal_dark", [(x0, y0, z0 + zz), (x1, y1, z0 + zz)], RAIL_R, 4, "#70747a")
        n = max(2, int(L / .22))
        for k in range(n + 1):
            t = k / n
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            m.box("metal_dark", (px, py, ground(px, py) + FENCE_H * .55), (.03, .03, FENCE_H * 1.1), rot=0, color="#7d8187")


def _wire_fence(m, pts, closed=True, h=1.1, r=None):
    """posts + two rails, rural/yard fence"""
    smp = _samples(pts, closed, 2.6)
    for x, y in smp:
        m.tube("wood", [(x, y, ground(x, y)), (x, y, ground(x, y) + h)], .05, 5, "#8f8d88")
    for i in range(len(smp) - 1):
        x0, y0 = smp[i]; x1, y1 = smp[i + 1]
        for zz in (h * .4, h * .7, h * .98):
            m.tube("metal_dark", [(x0, y0, ground(x0, y0) + zz), (x1, y1, ground(x1, y1) + zz)], RAIL_R, 4, "#70747a")


def _clothesline(m, x0, y0, x1, y1, r):
    for x, y in ((x0, y0), (x1, y1)):
        m.tube("wood", [(x, y, ground(x, y)), (x, y, ground(x, y) + 2.1)], .045, 5, "#6b4a33")
    m.tube("metal_dark", [(x0, y0, ground(x0, y0) + 1.8), (x1, y1, ground(x1, y1) + 1.8)], .008, 4, "#4a4d50")
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(2, int(L / 2.2))
    for k in range(n):
        t = (k + .7) / (n + .4)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        ca = affinity.rotate(SBox(-.4, -.55, .4, .55), rng_deg(r, "cl", k), origin=(0, 0))
        ang = rng_deg(r, "cl", k)
        # cloth hangs as a slightly tilted quad
        zt = ground(cx, cy) + 1.78
        m.quad("fabric", (cx - .30, cy, zt), (cx + .30, cy, zt), (cx + .27, cy + .06, zt - .85), (cx - .27, cy + .06, zt - .85),
               color=r.choice(CLOTH))


def rng_deg(r, *a):
    return r.random() * 360


def _sandbox(m, cx, cy, r=None):
    l, w, h = SANDBOX
    z0 = ground(cx, cy)
    for dx, dy, sx, sy in [(-l / 2, 0, .12, w), (l / 2, 0, .12, w), (0, -w / 2, l, .12), (0, w / 2, l, .12)]:
        m.box("wood", (cx + dx, cy + dy, z0 + h / 2), (sx, sy, h), rot=0, color="#7d6f5a")
    m.quad("sand", (cx - l / 2 + .06, cy - w / 2 + .06, z0 + h - .08), (cx + l / 2 - .06, cy - w / 2 + .06, z0 + h - .08),
           (cx + l / 2 - .06, cy + w / 2 - .06, z0 + h - .08), (cx - l / 2 + .06, cy + w / 2 - .06, z0 + h - .08))


def _landing(m, b, r):
    """paved landing + worn path in front of the main free edge"""
    es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 30]
    if not es:
        return None
    e = max(es, key=lambda e: e["len"])
    ring = b["ring"]
    p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    nx, ny = e["normal"]
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    cx, cy = mx + nx * (LAND_W / 2 + .6), my + ny * (LAND_W / 2 + .6)
    land = _rot_rect(cx, cy, LAND_L, LAND_W, ang)
    s = surfaces(_CELL)
    box = cell_box(_CELL)
    land = land.intersection(box)
    for bad in ("carriageway", "building", "water"):
        if s.get(bad) and land.intersects(s[bad]):
            return None
    if land.area > 4:
        m.drape("paving", land, .12, step=2)
    pcx, pcy = mx + nx * (LAND_W + PATH_L / 2 + .6), my + ny * (LAND_W + PATH_L / 2 + .6)
    path = _rot_rect(pcx, pcy, PATH_L, PATH_W, ang).intersection(box)
    ok = not any(s.get(bad) and path.intersects(s[bad]) for bad in ("carriageway", "building", "water"))
    if ok and path.area > 6:
        m.drape("soil", path, .07, step=2)
    return (mx + nx * 3.0, my + ny * 3.0, ang)


def build(cell, m, lod):
    global _CELL
    _CELL = cell
    if lod > 0:
        return
    r = rng(cell, "c12")
    s = surfaces(cell)
    # ---- kindergarten yard: fenced plot on the street side (kept inside the cell box)
    segs = [[(7001, 801.5), (7006, 801.5)], [(7009, 801.5), (7016.5, 801.5)], [(7016.5, 801.5), (7016.5, 808)],
            [(7001, 808), (7001, 801.5)]]
    for a, bb in segs:
        _panel_fence(m, [a, bb], closed=False, r=r)
    for gx in (7006, 7009):
        m.box("metal_dark", (gx, 801.5, ground(gx, 801.5) + FENCE_H / 2 + .1), (POST * 1.4, POST * 1.4, FENCE_H + .2), color="#565c61")
    _sandbox(m, 7004.5, 804.5, r)
    # worn path from the gate
    m.drape("soil", _rot_rect(7007.5, 800.6, 2.2, 2.4, 0), .07, step=2)
    # ---- tower courtyards: landings + worn paths
    for bid in ("w166205274", "w166205223", "w166205225", "w166205226", "w315436246",
                "w1184230532", "w1184230533", "w1184230534", "w166203790"):
        _landing(m, D.by_id[bid], r)


def place(cell):
    global _CELL
    _CELL = cell
    r = rng(cell, "c12p")
    # kindergarten play equipment and parent benches
    yield "furniture/swing", 7003.0, 805.5, ground(7003, 805.5), 20, 1.0
    yield "furniture/slide", 7008.0, 805.5, ground(7008, 805.5), 200, 1.0
    yield "furniture/climbing_frame", 7013.5, 804.5, ground(7013.5, 804.5), 90, 1.0
    yield "furniture/bench", 7003.0, 802.3, _z(7003, 802.3), 180, 1.0
    yield "furniture/bench", 7012.0, 802.3, _z(7012, 802.3), 180, 1.0
    yield "furniture/bin_steel", 7007.6, 802.2, ground(7007.6, 802.2), 0, 1.0
    # benches and bins at the tower entrances
    for bid in ("w166205274", "w166205223", "w166205225", "w166205226"):
        b = D.by_id[bid]
        es = [e for e in b["edges"] if e["party"] < .5 and e.get("road_dist", 99) < 30]
        if not es:
            continue
        e = max(es, key=lambda e: e["len"])
        ring = b["ring"]
        p, q = ring[e["i"]], ring[(e["i"] + 1) % len(ring)]
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        nx, ny = e["normal"]
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        bx, by = mx + nx * 2.6 + (q[0] - p[0]) / len(ring) * 1.4, my + ny * 2.6 + (q[1] - p[1]) / len(ring) * 1.4
        bx, by = R.push_out(bx, by, .8)
        yield "furniture/bench_iron", bx, by, ground(bx, by), ang + 90, 1.0
        tx, ty = R.push_out(bx + nx * 1.6, by + ny * 1.6, .8)
        yield "furniture/bin_steel", tx, ty, ground(tx, ty), 0, 1.0