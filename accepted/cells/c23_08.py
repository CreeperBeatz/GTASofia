"""Cell c23_08 — Св. Наум / Гребен планина, north Lozenets.

Mostly 1960s-80s apartment blocks (4-8 floors) with small shops on Св. Наум,
a row of garages under Гребен планина and a kiosk at № 23. The map already
gives the streets and a few footways; what it misses is the life in between:

- worn gravel shortcuts from the door of every building to the street
  (marched from the mapped entrances, stopped at the carriageway);
- clothes lines, a sandbox, tyre planters and dirt patches sampled into
  the free yard ground between the blocks;
- a bench and a bin by the kiosk, benches in the courts.

Everything is placed with tests against traffic lanes and building
footprints, so nothing stands in the way of a car. Metres, z up.
"""
import math

import shapely
from shapely.geometry import Point, box

from ks import D, Wall, ground, rng, surfaces
import ks.roads as R

# ---- constants -------------------------------------------------------------
PATH_W = (0.9, 1.5)          # worn path width, m
PATH_STEP = 1.2              # march step, m
PATH_MAX = 40.0              # longest shortcut, m
YARD_STEP = 4.0              # sampling grid for yard features, m
SPOT_R = {"line": 3.2, "sandbox": 2.0, "tyres": 1.5, "dirt": 2.4}
CAPS = {"line": 4, "sandbox": 3, "tyres": 6, "dirt": 10}
NO_PATH = ("garage", "shed", "service", "retail")


def _sur(cell):
    """prepared surfaces + a union of building footprints near the cell"""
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


def _free(sf, hs, x, y, margin, r=0.0):
    """True when (x, y) with radius r is clear of lanes, buildings and steep ground"""
    if R.in_lane(x, y, margin):
        return False
    p = Point(x, y)
    if hs.intersects(p.buffer(r if r > 0 else 0.05)):
        return False
    return True


def _z_of(sf, x, y):
    """prop standing height above the terrain for the surface under (x, y)"""
    dz = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
          "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
          "playground": 0.06, "flowerbed": 0.06, "pitch": 0.06}
    return ground(x, y) + dz.get(_cls(sf, x, y) or "", 0.02)


# ---- worn paths from the doors ---------------------------------------------
def _paths(cell, m):
    for b in D.in_cell("buildings", cell):
        if b.kind in NO_PATH:
            continue
        r = rng(b.id, "path")
        ring = b.ring
        for e in b.get("entrances") or []:
            i = e["edge"]
            p, q = ring[i], ring[(i + 1) % len(ring)]
            er = b.edges[i]
            if er.get("party", 0) > 0.5:
                continue                       # door into the neighbour
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            dx, dy = dx / L, dy / L
            nx, ny = er["normal"]
            x = p[0] + dx * e["at"] + nx * 0.4
            y = p[1] + dy * e["at"] + ny * 0.4
            if not _free(_sf_cell(cell), _hs_cell(cell), x, y, 0.25):
                continue
            pts = [(x, y)]
            t = 0.0
            z0 = ground(x, y)
            while t < PATH_MAX:
                t += PATH_STEP
                x, y = x + nx * PATH_STEP, y + ny * PATH_STEP
                if not _free(_sf_cell(cell), _hs_cell(cell), x, y, 0.25):
                    break
                if abs(ground(x, y) - z0) > 3.0:
                    break                       # a cliff, not a path
                pts.append((x, y))
            if len(pts) >= 3:
                w = r.uniform(*PATH_W)
                m.ribbon("gravel", pts, w, lambda xs, ys: ground(xs, ys) + 0.04)


_sf_cache = {}
def _sf_cell(cell):
    return _sur(cell)[0]


def _hs_cell(cell):
    return _sur(cell)[1]


# ---- yard features ----------------------------------------------------------
def _clear_line(sf, hs, x, y, rot):
    """a 5.2 m clothes line needs a corridor, not a disc"""
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for s in (-2.6, -1.3, 0.0, 1.3, 2.6):
        for v in (-0.4, 0.4):
            px, py = x + ca * s - sa * v, y + sa * s + ca * v
            if R.in_lane(px, py, 0.8) or hs.intersects(Point(px, py).buffer(0.05)):
                return False
    return True


def _yard_spots(cell, n_target=40):
    """deterministic list of (x, y, kind, rot) in the free yard ground"""
    key = "spots." + cell
    v = _yard_spots.__dict__.setdefault(key, None)
    if v is not None:
        return v
    sf, hs = _sur(cell)
    x0, y0, x1, y1 = D.cells[cell]["bounds"]
    r = rng(cell, "yard")
    cand = []
    yy = y0 + YARD_STEP / 2
    while yy < y1:
        xx = x0 + YARD_STEP / 2
        while xx < x1:
            if _cls(sf, xx, yy) in ("yard", "grass") and _free(sf, hs, xx, yy, 1.2):
                cand.append((xx + r.uniform(-1.5, 1.5), yy + r.uniform(-1.5, 1.5)))
            xx += YARD_STEP
        yy += YARD_STEP
    r.shuffle(cand)
    out, used = [], []
    kinds = list(CAPS)
    made = {k: 0 for k in kinds}
    for (x, y) in cand:
        if len(out) >= n_target:
            break
        k = kinds[r.randrange(len(kinds))]
        if made[k] >= CAPS[k]:
            continue
        rad = SPOT_R[k]
        if any(math.hypot(x - ux, y - uy) < rad + ur for ux, uy, ur in used):
            continue
        rot = r.uniform(0, 360)
        if k == "line":
            ok = _clear_line(sf, hs, x, y, rot)
        else:
            ok = _free(sf, hs, x, y, 1.0, rad)
        if not ok:
            continue
        out.append((x, y, k, rot))
        used.append((x, y, rad))
        made[k] += 1
    _yard_spots.__dict__[key] = out
    return out


def _clothesline(m, x, y, rot, r):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    z = ground(x, y)
    for s in (-2.6, 2.6):
        px, py = x + ca * s, y + sa * s
        m.tube("metal", [(px, py, z - 0.1), (px, py, z + 1.9)], 0.045, 6, "#7e8285")
    pts = []
    for k in range(9):
        t = k / 8
        s = -2.6 + 5.2 * t
        pts.append((x + ca * s, y + sa * s,
                    z + 1.86 - 0.38 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 5, "#54575a")
    for k in range(4):
        if r.random() < 0.45:
            continue
        s = -1.8 + 1.2 * k
        pz = z + 1.84 - 0.3 * math.sin(math.pi * (s + 2.6) / 5.2)
        col = r.choice(["#b9c0c4", "#c9b8a4", "#7d8a99", "#d6d2c6", "#96a48f",
                        "#a8b0bc", "#c4b49a"])
        w, h = r.uniform(0.6, 0.85), r.uniform(0.8, 1.05)
        ax, ay = x + ca * (s - w / 2), y + sa * (s - w / 2)
        bx, by = x + ca * (s + w / 2), y + sa * (s + w / 2)
        m.quad("fabric", (ax, ay, pz), (bx, by, pz), (bx, by, pz - h),
               (ax, ay, pz - h), col)


def _sandbox(m, x, y, rot, r):
    z = ground(x, y)
    s = r.uniform(1.0, 1.3)
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    ring = []
    for u, v in ((-s, -s), (s, -s), (s, s), (-s, s)):
        ring.append((x + ca * u - sa * v, y + sa * u + ca * v))
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        m.wall("wood", Wall(p, q, z - 0.1, z + 0.3), color="#8a6b48")
    m.polygon("sand", ring, lambda xs, ys: ground(xs, ys) + 0.2, color=None)


def _tyres(m, x, y, rot, r):
    z = ground(x, y)
    prof = [(0.30, 0.0), (0.37, 0.06), (0.37, 0.13), (0.30, 0.19),
            (0.30, 0.25), (0.37, 0.31), (0.37, 0.38), (0.30, 0.44),
            (0.20, 0.46), (0.0, 0.46)]
    n = r.randint(2, 4)
    for k in range(n):
        m.revolve("rubber", prof,
                  (x + r.uniform(-0.5, 0.5), y + r.uniform(-0.5, 0.5), z + k * 0.21),
                  sides=10, color=r.choice(["#2c2c2e", "#33322f", "#3a3733"]))


def _dirt(m, x, y, rot, r):
    rr = r.uniform(1.8, 2.8)
    ring = [(x + rr * math.cos(a * math.pi / 9), y + rr * math.sin(a * math.pi / 9))
            for a in range(18)]
    m.polygon("soil", ring, lambda xs, ys: ground(xs, ys) + 0.05)


BUILD = {"line": _clothesline, "sandbox": _sandbox, "tyres": _tyres, "dirt": _dirt}


def build(cell, m, lod):
    if lod != 0:
        return
    _paths(cell, m)
    for (x, y, kind, rot) in _yard_spots(cell):
        BUILD[kind](m, x, y, rot, rng(x * 13 + y * 7, kind))


def place(cell):
    """Benches and shrubs on the sampled yard spots, plus the kiosk corner."""
    sf, _ = _sur(cell)
    # kiosk on Св. Наум: bench and bin on the pavement, facing the street
    yield ("furniture/bench", 2874.0, 97.6, _z_of(sf, 2874.0, 97.6), -90, 1.0)
    yield ("furniture/bin_steel", 2876.2, 97.4, _z_of(sf, 2876.2, 97.4), 0, 1.0)
    # courts: a bench or two and shrubs where the dirt patches are
    nb = 0
    for (x, y, kind, rot) in _yard_spots(cell):
        if kind == "dirt" and nb < 6:
            yield ("trees/shrub", x + 0.6, y + 0.5, _z_of(sf, x, y), rot, 1.0)
        elif kind in ("line", "sandbox") and nb < 4 and rng(x, y, "seat").random() < 0.6:
            yield ("furniture/bench_iron", x, y, _z_of(sf, x, y), rot, 1.0)
            nb += 1