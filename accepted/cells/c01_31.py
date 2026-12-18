"""c01_31 - the edge of Lyulin 9: the last village streets (Poruchik Ivan Boychev,
Parteniya Zografski, Tsvetnica) run into the new panel blocks 984-986 and the
garage cooperatives along Krим. This file fills what the generic modules leave
empty: worn dirt paths from the village houses to the street, low wire fences and
tyre planters in the front yards, clothes lines and vegetable patches behind,
concrete slab paths from every staircase of the panel blocks, entrance pads,
transformer huts in the courtyards, a gravel apron in front of the garages and
a paved forecourt for the Chorbadzhi Marko restaurant.

Everything is placed from the map data (buildings, entrances, surfaces, roads);
heights come from ground(x, y); nothing stands in a traffic lane or inside a
building, and all geometry stays inside the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

# ---- sizes (m) -------------------------------------------------------------------
PATH_W = 1.5          # worn dirt path from a village house to the street
SLAB_W = 1.9          # concrete slab path from a staircase of the panel blocks
FENCE_H = 1.05        # wire fence posts
WIRE_Z = (0.35, 0.65, 0.95)
TIRE_R = 0.36
SOIL_DZ = 0.08        # vegetable patches and worn paths sit above the grass (+.06)
SLAB_DZ = 0.09        # slab paths on grass
GRAVEL_DZ = 0.08      # garage apron
PAV_Z = 0.13          # pavement height, for props standing on it

TIRE_COL = ["#7c4a38", "#3c5a68", "#4a4a48", "#6a6258", "#8a5a3a"]
WOOD = "#6b4a33"

_CTX = {}


def _ctx(cell):
    """(cell box, box + 1.5 m safety margin, buildings near the cell shrunk 0.3 m)."""
    if cell not in _CTX:
        bx = cell_box(cell)
        near = bx.buffer(30)
        hs = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings
                                if b.poly().intersects(near)] or [Point(1e9, 1e9)])
        shapely.prepare(hs)
        _CTX[cell] = (bx, bx.buffer(1.5), hs)
    return _CTX[cell]


def _cls_at(sf, x, y):
    for k, g in sf.items():
        if g is not None:
            try:
                if g.contains(Point(x, y)):
                    return k
            except Exception:
                pass
    return None


def _free(x, y, hs, gap=.35):
    """True when a point may carry something: not in a lane, not in a building."""
    return not R.in_lane(x, y, gap) and not hs.contains(Point(x, y))


def _rect(c, u, v, hu, hv):
    """Rotated rectangle outline around c, half-lengths hu along u and hv along v."""
    return [(c[0] + u[0] * s + v[0] * w, c[1] + u[1] * s + v[1] * w)
            for s, w in ((-hu, -hv), (hu, -hv), (hu, hv), (-hu, hv))]


def build(cell, m, lod):
    if lod > 0:
        return                                    # lod 1: nothing, the budget is tiny here
    bx, bxg, hs = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "streets")
    bs = D.in_cell("buildings", cell)
    houses = [b for b in bs if b["kind"] == "house" or (b["kind"] == "yes" and (b["levels"] or 1) <= 2)]
    blocks = [b for b in bs if (b["levels"] or 0) >= 8]

    _village(m, houses, sf, hs, bxg, r)
    _panel_yards(m, blocks, sf, hs, bxg, r)
    _garage_apron(m, bs, hs, bxg)
    pad = _rest_pad(D.by_id["m1852924688"], hs, bxg)
    if pad:
        m.drape("paving", Polygon(pad[0]), PAV_Z - .03, 2.0)


# ================================================================= village part
def _village(m, houses, sf, hs, bxg, r):
    for b in houses:
        e = b.main_edge()
        if not e.get("road") or (e.get("road_dist") or 99) > 16:
            continue
        i = e["i"]
        ring = b["ring"]
        p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
        d = q - p; L = float(np.hypot(*d))
        if L < 3:
            continue
        t = d / L
        n = np.array(e["normal"], float); n = n / (np.linalg.norm(n) or 1)
        c = p + d * .5
        door = c + n * .3

        # ---- worn dirt path from the door towards the street
        if r.random() < .9:
            pts = [tuple(door)]
            for s in np.arange(.8, 17, .8):
                x, y = (door + n * s)[:2]
                if R.in_lane(x, y, .3) or not bxg.contains(Point(x, y)) or hs.contains(Point(x, y)):
                    break
                pts.append((x, y))
                if _cls_at(sf, x, y) in ("pavement", "path_paved"):
                    break
            if len(pts) >= 3:
                m.ribbon("soil", pts, PATH_W * r.uniform(.85, 1.2),
                         lambda xs, ys: ground(xs, ys) + SOIL_DZ)

        # ---- low wire fence along the front, gate gap where the path leaves
        if r.random() < .42 and (e.get("road_dist") or 99) > 7:
            off = 2.2
            half = min(7.0, L * .45)
            _wire_fence(m, (c - t * half + n * off, c + t * half + n * off), hs, bxg)

        # ---- behind the house: clothes line, vegetable patch, tyres
        proj = (np.array(ring, float) - c) @ n
        back = c + n * (float(proj.min()) - 3.0)
        if _free(back[0], back[1], hs) and bxg.contains(Point(*back[:2])) and r.random() < .55:
            if r.random() < .6:
                _clothes_line(m, back, t, hs, bxg)
            else:
                _veg_patch(m, back, t, hs, bxg, r)
        if r.random() < .4:
            for _ in range(r.randint(1, 3)):
                u, v = r.uniform(-4, 4), r.uniform(2.5, 5.5)
                x, y = (c + t * u + n * v)[:2]
                if _free(x, y, hs) and bxg.contains(Point(x, y)):
                    _tyre(m, x, y, ground(x, y), r)


def _wire_fence(m, line, hs, bxg):
    """Concrete posts every 2.5 m with three wire runs; a 1.6 m gate gap in the middle."""
    (x0, y0), (x1, y1) = [(float(a[0]), float(a[1])) for a in line]
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2.5:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    gap = .8
    runs = [(0, L * .5 - gap), (L * .5 + gap, L)]
    for s0, s1 in runs:
        k = max(1, int(round((s1 - s0) / 2.5)))
        for j in range(k + 1):
            s = s0 + (s1 - s0) * j / k
            x, y = x0 + ux * s, y0 + uy * s
            if not _free(x, y, hs, .4) or not bxg.contains(Point(x, y)):
                continue
            z = ground(x, y)
            m.prism("concrete", [(x - .06, y - .06), (x + .06, y - .06),
                                 (x + .06, y + .06), (x - .06, y + .06)],
                    z, z + FENCE_H, color="#a9a59b")
    hs1 = hs.buffer(.12)                                 # ring vertices sit +-1 cm off the samples
    for wz in WIRE_Z:
        for s0, s1 in runs:
            pts = []
            for s in np.arange(s0, s1 + .01, max(1.2, (s1 - s0) / 6)):
                x, y = x0 + ux * min(s, s1), y0 + uy * min(s, s1)
                if not bxg.contains(Point(x, y)) or R.in_lane(x, y, .25) or hs1.contains(Point(x, y)):
                    if pts:
                        break
                    continue
                pts.append((x, y, ground(x, y) + wz))
            if len(pts) >= 2:
                m.tube("metal_dark", pts, .02, 3, "#4a4640")


def _clothes_line(m, c, t, hs, bxg):
    half = 3.0
    a = np.asarray(c, float) - t * half
    b = np.asarray(c, float) + t * half
    mid = ((a[0] + b[0]) * .5, (a[1] + b[1]) * .5)
    for x, y in ((a[0], a[1]), mid, (b[0], b[1])):        # posts and the sagging wire must stay clear
        if not bxg.contains(Point(x, y)) or not _free(x, y, hs, .4):
            return
    za, zb = ground(*a[:2]), ground(*b[:2])
    for (x, y, z) in ((a[0], a[1], za), (b[0], b[1], zb)):
        m.prism("wood", [(x - .04, y - .04), (x + .04, y - .04),
                         (x + .04, y + .04), (x - .04, y + .04)],
                z, z + 1.8, color=WOOD)
    zm = ground(*mid) + 1.68
    m.tube("metal", [(a[0], a[1], za + 1.75), (mid[0], mid[1], zm),
                     (b[0], b[1], zb + 1.75)], .008, 3, "#8a877f")


def _veg_patch(m, c, t, hs, bxg, r):
    w, h = r.uniform(2.5, 3.5), r.uniform(4.5, 6.5)
    a = math.atan2(t[1], t[0])
    u = (math.cos(a), math.sin(a)); v = (-u[1], u[0])
    ring = _rect(c, u, v, h / 2, w / 2)
    if any(not bxg.contains(Point(*pt)) or hs.contains(Point(*pt)) for pt in ring):
        return
    m.drape("soil", Polygon(ring), SOIL_DZ, 2.0)
    for k in range(2):                                    # two rows of low green
        s = -h / 2 + (k + .5) * h / 2.6
        rows = _rect((c[0] + u[0] * s, c[1] + u[1] * s), u, v, .35, w * .35)
        m.drape("grass", Polygon(rows), SOIL_DZ + .10, 2.0)


def _tyre(m, x, y, z, r):
    m.revolve("rubber", [(TIRE_R * .55, 0), (TIRE_R, .05), (TIRE_R, .25), (TIRE_R * .55, .3)],
              (x, y, z + .01), 8, TIRE_COL[r.randrange(len(TIRE_COL))])


# ================================================================= panel yards
def _panel_yards(m, blocks, sf, hs, bxg, r):
    for b in blocks:
        ring = b["ring"]
        for e in b.get("entrances") or []:
            i = e["edge"]
            p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
            edge = b["edges"][i]
            n = np.array(edge["normal"], float); n = n / (np.linalg.norm(n) or 1)
            d = q - p; L = float(np.hypot(*d)) or 1.0
            t = d / L
            door = p + d * min(max(e.get("at", 1.5) / L, 0), 1)
            # entrance pad
            pad = _rect(door, t, n, 2.2, .9)
            if all(bxg.contains(Point(*pt)) for pt in pad):
                m.drape("concrete", Polygon(pad), SLAB_DZ + .01, 2.0, "#9b968b")
            # slab path out to the first pavement / carriageway (starts past the pad)
            pts = [tuple((door + n * 1.7)[:2])]
            for s in np.arange(1.3, 60, 1.3):
                x, y = (door + n * s)[:2]
                if not bxg.contains(Point(x, y)):
                    break
                if s > 3 and hs.contains(Point(x, y)):
                    break
                pts.append((x, y))
                if _cls_at(sf, x, y) in ("pavement", "carriageway", "path_paved", "parking") \
                        or R.in_lane(x, y, .2):
                    break
            if len(pts) >= 3:
                m.ribbon("paving_slab", pts, SLAB_W, lambda xs, ys: ground(xs, ys) + SLAB_DZ)
        # transformer hut in the courtyard of the block
        c = np.array(b["centre"], float)
        for _ in range(2):
            for _try in range(40):
                a = r.uniform(0, 2 * math.pi); rad = r.uniform(12, 30)
                x, y = (c + np.array([math.cos(a), math.sin(a)]) * rad)[:2]
                if not bxg.contains(Point(x, y)) or not _free(x, y, hs, .5):
                    continue
                if hs.distance(Point(x, y)) < 2.5:
                    continue
                if _cls_at(sf, x, y) not in ("grass", "yard", "bare"):
                    continue
                z = ground(x, y)
                m.prism("concrete", [(x - .8, y - .55), (x + .8, y - .55),
                                     (x + .8, y + .55), (x - .8, y + .55)],
                        z, z + 2.0, color="#b0aca0")
                m.prism("concrete_panel", [(x - .9, y - .65), (x + .9, y - .65),
                                           (x + .9, y + .65), (x - .9, y + .65)],
                        z + 2.0, z + 2.16, color="#9d9a90")
                break


# ================================================================= garage apron
def _garage_apron(m, bs, hs, bxg):
    for b in bs:
        if b["kind"] == "garage":
            pass
        elif b["kind"] in ("yes", "shed") and (b["levels"] or 1) <= 1:
            if b.main_edge().get("road") != "Крим":
                continue
        else:
            continue
        e = b.main_edge()
        i = e["i"]
        ring = b["ring"]
        p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
        n = np.array(e["normal"], float); n = n / (np.linalg.norm(n) or 1)
        a = p + n * .4; bb = q + n * 3.6
        if R.in_lane(*a[:2], .2) or R.in_lane(*bb[:2], .2):
            continue
        ringp = [tuple((p + n * .3)[:2]), tuple((q + n * .3)[:2]), tuple(bb[:2]), tuple(a[:2])]
        if any(not bxg.contains(Point(*pt)) or hs.contains(Point(*pt)) for pt in ringp):
            continue
        m.drape("gravel", Polygon(ringp), GRAVEL_DZ, 2.0)


# ================================================================= restaurant forecourt
def _rest_pad(b, hs, bxg):
    """Paved forecourt towards the nearest road of Chorbadzhi Marko. Returns
    (ring, centre, u, v) or None when it would not fit."""
    c = np.array(b["centre"], float)
    best = None
    for rd in R.drivable():
        ln = R.line(rd)
        dd = ln.distance(Point(*c))
        if best is None or dd < best[0]:
            q = ln.interpolate(ln.project(Point(*c)))
            best = (dd, np.array([q.x, q.y]) - c)
    v = best[1] / (np.linalg.norm(best[1]) or 1)
    ring = np.array(b["ring"], float)
    wall = c + v * float(((ring - c) @ v).max())
    tc = wall + v * 3.0
    a = math.atan2(v[1], v[0])
    u = (math.cos(a), math.sin(a)); vv = (-u[1], u[0])
    pad = _rect(tc, u, vv, 2.5, 4.5)
    if any(not bxg.contains(Point(*pt)) or R.in_lane(*pt, .2) or hs.contains(Point(*pt)) for pt in pad):
        return None
    return pad, tc, u, vv


# ================================================================= props
def place(cell):
    bx, bxg, hs = _ctx(cell)
    sf = surfaces(cell)
    r = rng(cell, "props")

    def ok(x, y, gap=.35):
        return bxg.contains(Point(x, y)) and not R.in_lane(x, y, gap) and not hs.contains(Point(x, y))

    def z_at(x, y):
        return float(ground(x, y)) + (PAV_Z if _cls_at(sf, x, y) in ("pavement", "path_paved") else .05)

    # benches by the staircases of the two big blocks, facing the wall
    for bid in ("w26671245", "w26672629"):
        b = D.by_id[bid]
        made = 0
        for e in b.get("entrances") or []:
            if made >= 2:
                break
            i = e["edge"]
            ring = b["ring"]
            p = np.array(ring[i], float); q = np.array(ring[(i + 1) % len(ring)], float)
            n = np.array(b["edges"][i]["normal"], float); n = n / (np.linalg.norm(n) or 1)
            d = q - p; L = float(np.hypot(*d)) or 1.0
            door = p + d * min(max(e.get("at", 1.5) / L, 0), 1)
            for side in (-1, 1):
                x, y = (door + n * 3.2 + (d / L) * side * 4.0)[:2]
                if not ok(x, y, 1.0) or _cls_at(sf, x, y) not in ("grass", "yard", "bare"):
                    continue
                rot = math.degrees(math.atan2(-n[1], -n[0])) + r.uniform(-6, 6)
                yield "furniture/bench_iron", x, y, z_at(x, y), rot, 1.0
                made += 1
                break

    # bike racks by blocks 984, 985 and in the yard south-east of 986
    for x, y, rot in ((-1551.0, 4686.0, 90.0), (-1585.0, 4644.0, 90.0), (-1462.0, 4645.0, 120.0)):
        if ok(x, y):
            yield "furniture/bike_rack", x, y, z_at(x, y), rot, 1.0

    # waste container pair at the north edge of block 986
    x, y = -1441.0, 4660.5
    if ok(x, y):
        yield "furniture/container", x, y, z_at(x, y), 135.0, 1.0
        x2, y2 = x + 1.7, y + 1.7
        if ok(x2, y2):
            yield "furniture/container_green", x2, y2, z_at(x2, y2), 138.0, 1.0

    # restaurant forecourt: a few tables and a bin
    pad = _rest_pad(D.by_id["m1852924688"], hs, bxg)
    if pad:
        _, tc, u, vv = pad
        for du, dv in ((-1.2, -2.0), (1.2, 1.5), (-1.5, 2.8)):
            x, y = tc[0] + u[0] * du + vv[0] * dv, tc[1] + u[1] * du + vv[1] * dv
            if ok(x, y, .5):
                yield "furniture/picnic_table", x, y, z_at(x, y), r.uniform(0, 180), 1.0
        x, y = (tc[0] + vv[0] * 3.6, tc[1] + vv[1] * 3.6)
        if ok(x, y, .5):
            yield "furniture/bin_steel", x, y, z_at(x, y), 0.0, 1.0