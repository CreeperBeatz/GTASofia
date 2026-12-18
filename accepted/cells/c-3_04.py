"""c-3_04 - Ovcha Kupel 1, south part: courtyards between the blocks.

The blocks (blk 1, Ljublyana 38, the 1992 tower, the 2000s flats) stand in big open
yards with grass, trees and parked cars. What the generic modules leave empty:
  - worn desire-line paths from the block entrances towards the streets they use,
  - benches under the courtyard trees, a small children's corner by the bus stop,
  - clothes lines and a sandbox in the old village yards.
All sizes in metres; heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, box
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CELL = "c-3_04"
BOX = cell_box(CELL)
SF = surfaces(CELL)
_ORDER = ("building", "carriageway", "pavement", "path_paved", "parking", "tram_bed", "water", "grass", "yard", "bare", "path_unpaved")
_PREP = {}
for _k, _g in SF.items():
    if _g is not None and not _g.is_empty:
        shapely.prepare(_g)
        _PREP[_k] = _g
_PATH_DZ = 0.09          # worn path sits 3 cm above the yard / grass surface (0.06)
_PATH_W = 1.5


def cls_at(x, y):
    """Surface class under a point ('' when nothing mapped)."""
    p = Point(x, y)
    for k in _ORDER:
        g = _PREP.get(k)
        if g is not None and shapely.contains(g, p):
            return k
    return ""


# the checker's idea of "a building": every mapped footprint near the cell, shrunk 30 cm
_bx = D.cells[CELL]["bounds"]
_near = shapely.box(*_bx).buffer(30)
_HS = shapely.union_all([b.poly().buffer(-.3) for b in D.buildings if b.poly().intersects(_near)])
shapely.prepare(_HS)


def _blocked(x, y, gap=0.3):
    """True when a structure point at x, y would clash with a building or a lane."""
    if shapely.contains(_HS, Point(x, y)):
        return True
    if R.in_lane(x, y, gap):
        return True
    return cls_at(x, y) in ("building", "carriageway", "pavement", "path_paved", "water", "tram_bed")


def _in_box(x, y, m=0.8):
    x0, y0, x1, y1 = BOX.bounds
    return x0 + m <= x <= x1 - m and y0 + m <= y <= y1 - m


def _clear(p, n, s, w):
    """True when the whole path cross-section at distance s is free ground (no building, no lane)."""
    for off in (-w / 2, 0.0, w / 2):
        x, y = p[0] + n[0] * s - n[1] * off, p[1] + n[1] * s + n[0] * off
        if not _in_box(x, y):
            return False
        c = cls_at(x, y)
        if c in ("building", "carriageway", "pavement", "path_paved", "water", "tram_bed"):
            return False
        if R.in_lane(x, y, 0.2):
            return False
    return True


def _desire_line(m, p, n, length, color, w=_PATH_W):
    """A worn path from the facade point p along the outward normal n; stops where a
    pavement / carriageway / another building starts."""
    hit = None
    s = 0.5
    while s < length:
        if not _clear(p, n, s, w):
            break
        hit = s
        s += 0.5
    if hit is None or hit < 2.0:
        return
    q = (p[0] + n[0] * hit, p[1] + n[1] * hit)
    m.ribbon("soil", [p, q], w, lambda xs, ys: ground(xs, ys) + _PATH_DZ, color=color)


def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(CELL, "cell")
    for b in D.in_cell("buildings", CELL):
        if b["area"] < 130 or b["kind"] in ("garages", "garage", "shed"):
            continue
        ring = b["ring"]
        for e in b["edges"]:
            if e["party"] > 0.5 or e["len"] < 8:
                continue
            i = e["i"]
            p0, p1 = np.array(ring[i]), np.array(ring[(i + 1) % len(ring)])
            mid = (p0 + p1) / 2
            n = np.array(e["normal"], float)
            if cls_at(*(mid + n * 2.0)) in ("pavement", "carriageway", "building", "path_paved"):
                continue                                  # facade already on a pavement
            for k in range(2 if e["len"] > 40 else 1):
                u = (k + 1) / ((2 if e["len"] > 40 else 1) + 1)
                p = p0 + (p1 - p0) * u + n * 0.3
                tint = "#b8ad97" if b["area"] < 800 else "#c6bfae"
                _desire_line(m, p, n, 32, tint, w=1.6 if r.random() < 0.5 else 1.3)
    _clothes_lines(m, lod)
    _sandbox(m)


# ------------------------------------------------------------------ village yards
_LINES = [(-2372.0, -770.0, 20.0), (-2350.0, -752.0, -35.0), (-2331.0, -700.0, 60.0), (-2318.0, -668.0, 10.0)]
_CLOTH = ("#d8d3c4", "#8f9aa6", "#b06a5a", "#7a8a6a")


def _clothes_lines(m, lod):
    """Two steel poles and a sagging wire, in the yard behind a house."""
    for x, y, deg in _LINES:
        if not _in_box(x, y):
            continue
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        # every pole base, pole top and wire end must stand on free ground
        pts = [(x + c * u, y + s * u) for u in (-2.2, 0.0, 2.2)]
        if any(_blocked(px, py, 0.5) for px, py in pts):
            continue
        z = ground(x, y) + 0.06
        for u in (-2.2, 2.2):
            px, py = x + c * u, y + s * u
            m.tube("metal", [(px, py, z), (px, py, z + 2.3)], 0.03, sides=5)
        top = [(x + c * t, y + s * t, z + 2.25 - 0.22 * (1 - (t / 2.2) ** 2)) for t in np.linspace(-2.2, 2.2, 7)]
        m.tube("metal_dark", top, 0.012, sides=4, caps=False)
        if lod == 0:                                     # a couple of hung clothes
            for j, t in enumerate((-1.2, 0.3, 1.4)):
                sag = 0.22 * (1 - (t / 2.2) ** 2)
                a = np.array([x + c * t, y + s * t, z + 2.24 - sag])
                b2 = np.array([x + c * (t + 0.55), y + s * (t + 0.55), z + 2.24 - 0.22 * (1 - ((t + 0.55) / 2.2) ** 2)])
                left = np.array([-s, c, 0.0]) * 0.02
                col = _CLOTH[j % len(_CLOTH)]
                m.quad("plastic", a - left, b2 - left, b2 + left + [0, 0, -0.95], a + left + [0, 0, -0.9], color=col)


def _sandbox(m):
    """A low wooden frame filled with sand, in the yard pocket by the bus stop."""
    x, y = -2261.0, -669.0
    ring = [(x - 1.1, y - 1.1), (x + 1.1, y - 1.1), (x + 1.1, y + 1.1), (x - 1.1, y + 1.1)]
    if not all(_in_box(cx, cy) and not _blocked(cx, cy) for cx, cy in ring):
        return
    if cls_at(x, y) not in ("yard", "grass"):
        return
    z = ground(x, y) + 0.06
    h = 0.28
    m.prism("wood", ring, z, z + h, color="#8a6a48")
    m.polygon("sand", ring, z + 0.18)


# ------------------------------------------------------------------ props
_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "grass": 0.06, "yard": 0.06, "wood": 0.06, "flowerbed": 0.06, "bare": 0.06,
       "path_unpaved": 0.02, "parking": 0.0, "carriageway": 0.0}


def place(cell):
    r = rng(CELL, "place")
    # benches under the big courtyard trees, near the blocks and the bus stop
    benches = [(-2298.0, -742.0, 118.0), (-2288.0, -724.0, -60.0), (-2270.0, -706.0, 30.0),
               (-2258.0, -694.0, -147.0), (-2247.0, -663.0, 90.0), (-2233.0, -655.0, 12.0),
               (-2352.0, -634.0, -80.0), (-2370.0, -618.0, 25.0)]
    for x, y, rot in benches:
        if _free(x, y):
            yield "furniture/bench_iron", x, y, _z(x, y), rot + r.uniform(-5, 5), 1.0
    # small children's corner in the yard pocket between the tower and Народен герой 12,
    # just north of the driveway by the Любляна bus stop
    for name, x, y, rot in (("furniture/swing", -2256.0, -671.0, 200.0), ("furniture/slide", -2253.0, -669.0, 160.0)):
        if _free(x, y, 2.5):
            yield name, x, y, _z(x, y), rot, 1.0
    # a picnic table where the village yards meet the path
    if _free(-2348.0, -712.0, 1.5):
        yield "furniture/picnic_table", -2348.0, -712.0, _z(-2348.0, -712.0), 15.0, 1.0


def _z(x, y):
    return ground(x, y) + _DZ.get(cls_at(x, y), 0.0)


def _free(x, y, gap=0.6):
    if not _in_box(x, y):
        return False
    if R.in_lane(x, y, gap):
        return False
    if shapely.contains(_HS, Point(x, y)):
        return False
    return cls_at(x, y) not in ("building", "carriageway", "water", "tram_bed")