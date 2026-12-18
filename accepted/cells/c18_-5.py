"""Cell c18_-5, Krastova vada Northwest: the everyday life between the blocks.

Worn dirt footpaths from every 4+ storey block to the pavement, concrete landing
pads at the entrances, waste containers and a few benches at the courtyard edge,
transformer huts, clothes lines in the garden strips south of Dimitar Dulyigerov,
hoarding panels around the five construction sites, and a clipped hedge screen
along the courtyard side of the long slab - on the Vilii Kazasyan side the
street runs against the wall, so nothing can stand there.

Every object is checked against the same rules the checker uses: the whole
drivable road network counts as a traffic lane, and every building footprint
near the cell is off limits.

lod 0: all of it. lod 1: only the footpaths (they read from above).
"""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, kit
from ks import roads as R

CELL = "c18_-5"
BOX = Polygon([(1800, -2600), (2000, -2600), (2000, -2400), (1800, -2400)])

PATH_W = 1.6          # worn footpath width (m)
PATH_DZ = 0.09        # above the terrain: 3 cm over the yard/grass surface
PAD_DZ = 0.11         # concrete landing pad at the entrance
FENCE_H = 2.0         # construction hoarding height
FENCE_PANEL = 2.5     # hoarding panel width
FENCE_COLS = ["#5d6f78", "#6a7a72", "#7d8288", "#59697a", "#68787e"]   # faded hoarding panels
HUT = (2.4, 1.7, 2.1)     # transformer hut L, W, H
HOARD_IDS = ("w1286910373", "w1351623953", "w1456718517", "w1456718518", "w1456718519")

_SF = None
_WALK = None
_LANE = None
_RINGS = None       # building footprints near the cell: nothing may stand in them
_HOARD = None       # [(fenced site polygon, its fence line)] - nothing inside or touching
_PATHS = None         # [(walk_poly, path_line, facade_pt, road_pt, road_ang, bid)]


# ---------------------------------------------------------------- base data
def _init():
    global _SF, _WALK, _LANE, _RINGS, _HOARD, _PATHS
    if _PATHS is not None:
        return
    _SF = surfaces(CELL)
    keep = [g for k in ("yard", "grass", "bare") for g in [_SF.get(k)] if g is not None and not g.is_empty]
    walk = unary_union(keep) if keep else Polygon()
    for k in ("building", "carriageway", "pavement", "path_paved", "tram_bed", "water", "cut", "parking"):
        g = _SF.get(k)
        if g is not None and not g.is_empty:
            walk = walk.difference(g)
    _WALK = walk.intersection(BOX)

    segs = []
    lane = []
    for r in D.in_cell("roads", CELL):
        if r.get("kind") in ("residential", "service") and len(r.get("pts") or []) > 1:
            segs.append((LineString(r["pts"]), r["pts"]))
            lane.append(LineString(r["pts"]).buffer((r.get("width") or 6) / 2 + 0.4, cap_style=2))
    _LANE = unary_union(lane) if lane else Polygon()
    out = []
    for b in D.buildings:
        if b.get("cell") != CELL or (b.get("kind") in ("construction",) or (b.get("tags") or {}).get("building") == "construction"):
            continue
        if (b.get("levels") or 0) < 4:
            continue
        poly = Polygon(b["ring"])
        best, bd = None, 1e9
        for s, pts in segs:
            d = poly.exterior.distance(s)
            if d < bd:
                best, bd = (s, pts), d
        if best is None or bd > 30:
            continue
        s, pts = best
        fp, rp = nearest_points(poly.exterior, s)
        fp, rp = Point(fp), Point(rp)
        # start just outside the facade so the path does not fight the wall
        c = poly.centroid
        out_v = np.array([fp.x - c.x, fp.y - c.y]); L = np.hypot(*out_v)
        if L < 1e-6:
            continue
        fp2 = Point(fp.x + out_v[0] / L * 0.4, fp.y + out_v[1] / L * 0.4)
        line = LineString([fp2, rp])
        pad = line.buffer(PATH_W / 2, cap_style="flat").intersection(_WALK).difference(_LANE)
        if pad.is_empty or pad.area < 3.0:
            continue
        ang = math.degrees(math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0]))
        out.append((pad, line, fp2, rp, ang, b["id"]))
    _PATHS = out
    near = BOX.buffer(3.0)
    _RINGS = [Polygon(b["ring"]) for b in D.buildings if Polygon(b["ring"]).intersects(near)]
    _HOARD = []
    for b in D.buildings:
        if b.get("cell") == CELL and b["id"] in HOARD_IDS:
            p = Polygon(b["ring"]).buffer(1.4, join_style="round")
            shapely.prepare(p)
            _HOARD.append((p, p.exterior))


def _z(x, y):
    g = ground(x, y)
    for k, dz in (("pavement", .13), ("path_paved", .13), ("cycleway", .13), ("grass", .06),
                  ("yard", .06), ("flowerbed", .06), ("path_unpaved", .02), ("bare", 0.0), ("parking", 0.0)):
        s = _SF.get(k)
        if s is not None and not s.is_empty and s.contains(Point(x, y)):
            return g + dz
    return g + .06


def _free(x, y, margin=.3):
    """A spot where something may stand: on footable ground, out of the traffic lane."""
    if not _WALK.contains(Point(x, y)) and not (_SF.get("pavement") or Polygon()).contains(Point(x, y)):
        return False
    if R.in_lane(x, y, margin):
        return False
    return True


def _spot_ok(x, y, lane_m=.25, ring_m=.35):
    """Like _free, but also clear of every building footprint near the cell
    (the checker tests points against footprints shrunk by .3 m)."""
    if not _free(x, y, lane_m):
        return False
    p = Point(x, y)
    return all(rg.distance(p) >= ring_m for rg in _RINGS)


def _box_ok(cx, cy, a, hl, hw, lane_m=.25, ring_m=.35):
    """Every corner and the middle of a rotated box (a, degrees from east) clear:
    panels are long, their corners reach into lanes and into neighbours."""
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    for u, v in ((0., 0.), (-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)):
        if not _spot_ok(cx + u * ca - v * sa, cy + u * sa + v * ca, lane_m, ring_m):
            return False
    return True


def _hedge_spot(x, y):
    """A hedge body is .36 m wide: keep it out of the lanes, out of the walls and
    out of the fenced construction sites (which stand 1.4 m off their rings)."""
    if not _spot_ok(x, y, .4, .6):
        return False
    p = Point(x, y)
    for poly, ext in _HOARD:
        if poly.contains(p) or ext.distance(p) < .9:
            return False
    return True


def _hedge_runs(p0, p1, step=.6, min_len=2.5):
    """The stretches of a hedge line where a hedge actually fits, as (q0, q1)."""
    a, b = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.hypot(*(b - a)))
    if L < min_len:
        return []
    n = max(2, int(L / step) + 1)
    ts = np.linspace(0, L, n)
    good = np.array([_hedge_spot(*(a + (b - a) * (t / L))) for t in ts])
    idx = np.flatnonzero(good)
    runs = []
    if len(idx):
        for g in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1):
            if ts[g[-1]] - ts[g[0]] >= min_len:
                runs.append((a + (b - a) * (ts[g[0]] / L), a + (b - a) * (ts[g[-1]] / L)))
    return runs


# ---------------------------------------------------------------- geometry
def build(cell, m, lod):
    if cell != CELL:
        return
    _init()
    r = rng(CELL, "cell")

    # ---- worn footpaths and entrance pads
    for pad, line, fp, rp, ang, bid in _PATHS:
        m.drape("soil", pad, PATH_DZ, 2.0 if lod == 0 else 8.0)
        if lod == 0:                                    # concrete landing at the door
            c = fp
            a = math.radians(ang + 90)
            dx, dy = math.cos(a), math.sin(a)
            L2 = max(1e-6, math.hypot(rp.x - fp.x, rp.y - fp.y))
            ux2, uy2 = (rp.x - fp.x) / L2, (rp.y - fp.y) / L2
            ring = [(c.x - dx * 1.1, c.y - dy * 1.1), (c.x + dx * 1.1, c.y + dy * 1.1),
                    (c.x + dx * 1.1 + ux2 * 1.4, c.y + dy * 1.1 + uy2 * 1.4),
                    (c.x - dx * 1.1 + ux2 * 1.4, c.y - dy * 1.1 + uy2 * 1.4)]
            m.drape("paving_slab", Polygon(ring), PAD_DZ, 2.0)

    if lod > 0:
        return

    # ---- hedge screen along the courtyard side of the long slab.
    # The Vilii Kazasyan side (edge 7) has the street against the wall: no room.
    b = D.by_id.get("w416791186")
    if b:
        ring = np.array(b["ring"], float)
        for i in (3, 5):
            e = next((e for e in b["edges"] if e["i"] == i), None)
            if not e:
                continue
            n = np.array(e["normal"], float); n = n / np.hypot(*n)
            runs = _hedge_runs(ring[i] + n * 1.2, ring[(i + 1) % len(ring)] + n * 1.2)
            for q0, q1 in runs:
                z = [ground(*q0) + .06, ground(*q1) + .06]
                kit.hedge(m, np.array([q0, q1]), z, 1.2, 0, rng(CELL, f"hedge{i}"))

    # ---- construction hoardings around the sites under way
    for bid in HOARD_IDS:
        b = D.by_id.get(bid)
        if not b:
            continue
        poly = Polygon(b["ring"]).buffer(1.4, join_style="round").intersection(BOX)
        if poly.is_empty:
            continue
        line = poly.exterior if poly.geom_type == "Polygon" else poly.geoms[0].exterior
        s = np.array(line.coords)
        d = np.hypot(*np.diff(s, axis=0).T)
        for i in range(len(s) - 1):
            L = d[i]
            if L < 1.2:
                continue
            k = max(1, int(L // FENCE_PANEL))
            for j in range(k):
                t0, t1 = j / k, (j + 1) / k
                q0 = s[i] + (s[i + 1] - s[i]) * t0
                q1 = s[i] + (s[i + 1] - s[i]) * t1
                cx, cy = (q0 + q1) / 2
                a = math.degrees(math.atan2(q1[1] - q0[1], q1[0] - q0[0]))
                # the panel is 2.4 m long: its corners, not just its middle,
                # must stay out of the lanes and out of every footprint
                if not _box_ok(cx, cy, a, FENCE_PANEL * .48, .025):
                    continue
                zc = ground(cx, cy) + FENCE_H / 2
                col = FENCE_COLS[int(r.random() * len(FENCE_COLS)) % len(FENCE_COLS)]
                m.box("metal", (cx, cy, zc), (FENCE_PANEL * 0.96, 0.05, FENCE_H), rot=a, color=col, bottom=False)

    # ---- clothes lines in the garden strips south of Dimitar Dulyigerov
    for (cx, cy, ln, ang) in ((1946.5, -2592.0, 6.0, 8), (1972.0, -2590.5, 5.0, -5), (1950.0, -2571.0, 5.5, 12)):
        a = math.radians(ang)
        dx, dy = math.cos(a), math.sin(a)
        p0 = (cx - dx * ln / 2, cy - dy * ln / 2); p1 = (cx + dx * ln / 2, cy + dy * ln / 2)
        if not (_spot_ok(*p0) and _spot_ok(*p1)):
            continue
        z0, z1 = ground(*p0), ground(*p1)
        for p, z in ((p0, z0), (p1, z1)):
            m.tube("metal_dark", [(p[0], p[1], z), (p[0], p[1], z + 2.0)], 0.035, 5)
        for h in (1.55, 1.85):
            mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (z0 + z1) / 2 + h - 0.12)
            m.tube("metal_dark", [(p0[0], p0[1], z0 + h), mid, (p1[0], p1[1], z1 + h)], 0.008, 4, caps=False)

    # ---- transformer huts in three courtyards
    for i, (hx, hy, ha) in enumerate(((1894.0, -2533.0, 20), (1936.0, -2506.0, 100), (1943.0, -2461.0, 60))):
        L, W, H = HUT
        if not _box_ok(hx, hy, ha, (L + .3) / 2, (W + .3) / 2):
            continue
        z = ground(hx, hy) + .06
        m.box("concrete", (hx, hy, z + .08), (L + .3, W + .3, .16), rot=ha)                 # plinth
        m.box("metal_dark", (hx, hy, z + .16 + H / 2), (L, W, H), rot=ha, color="#788076", bottom=False)
        m.box("metal_dark", (hx, hy, z + .16 + H + .04), (L + .12, W + .12, .08), rot=ha)   # rain hood


# ---------------------------------------------------------------- props
def place(cell):
    if cell != CELL:
        return
    _init()
    for pad, line, fp, rp, ang, bid in _PATHS:
        r = rng(bid, "yard")
        dx, dy = rp.x - fp.x, rp.y - fp.y
        L = math.hypot(dx, dy)
        if L < 4:
            continue
        ux, uy = dx / L, dy / L                     # towards the road
        px, py = -uy, ux                            # to the left of the walk
        mid = (fp.x + ux * L * .55, fp.y + uy * L * .55)
        # waste point at the courtyard edge, containers aligned with the road
        if r.random() < .8:
            wx, wy = rp.x - ux * 2.2 + px * 1.8, rp.y - uy * 2.2 + py * 1.8
            if _free(wx, wy, .3):
                n = 1 + (r.random() < .45)
                for i in range(int(n)):
                    xx, yy = wx + ux * 1.7 * i, wy + uy * 1.7 * i
                    if _free(xx, yy, .3):
                        yield ("furniture/container_green" if r.random() < .22 else "furniture/container"), xx, yy, _z(xx, yy), ang + r.uniform(-5, 5), 1.0
                if r.random() < .5:
                    yield "furniture/trashbag", wx + px * .9, wy + py * .9, _z(wx, wy), r.uniform(0, 360), r.uniform(.8, 1.1)
        # bench half way, facing back along the path
        if r.random() < .55:
            bx, by = mid[0] + px * 1.5, mid[1] + py * 1.5
            if _free(bx, by, .3):
                name = "furniture/bench_iron" if r.random() < .4 else "furniture/bench"
                yield name, bx, by, _z(bx, by), ang + 90 + r.uniform(-6, 6), .95 + .12 * r.random()
        # bin by the entrance
        if r.random() < .4:
            ex, ey = fp.x + ux * 1.6 + px * 1.1, fp.y + uy * 1.6 + py * 1.1
            if _free(ex, ey, .25):
                yield ("furniture/bin_stone" if r.random() < .5 else "furniture/bin_steel"), ex, ey, _z(ex, ey), r.uniform(0, 360), 1.0
        # bollards where the walk meets the pavement, so cars stay out
        if r.random() < .5:
            for s in (-1.3, 1.3):
                bx, by = rp.x - ux * 1.0 + px * s, rp.y - uy * 1.0 + py * s
                if not R.in_lane(bx, by, .2) and (_WALK.contains(Point(bx, by)) or (_SF.get("pavement") or Polygon()).contains(Point(bx, by))):
                    yield "furniture/bollard", bx, by, _z(bx, by), 0, 1.0