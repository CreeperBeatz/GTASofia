"""c-2_26: the south edge of Lyulin 7 (bl. 730, 729, 738, 726) along Полк. Стоян Топузов.
The generic modules give the blocks, roads, trees and the mapped footways; this file adds
what the data leaves empty: worn dirt paths from the pavement to the block doors, the
allotment garden strip west of bl. 726 (beds, low wire fence, inner path), the yard of
the kindergarten, sand boxes, clothes lines in the courtyards, flower beds at the street
and gravel aprons at the transformer huts. Nothing is invented: every path joins a real
door, gate or pavement; every prop is kept out of traffic lanes and out of buildings.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, LineString
from ks import D, ground, rng, surfaces, Wall
from ks import roads as R

CELL = "c-2_26"

# ---- sizes (m) --------------------------------------------------------------------
PATH_W = 0.9          # worn dirt path
GARD_W = 1.2          # gravel inner path of the allotment garden
BED_H = 0.14          # flower bed / allotment soil above the yard
PAD_DZ = 0.14         # paved pads stand a touch above the pavement
POST_H, POST_W = 1.05, 0.06
WIRE_Z = (0.45, 0.85)
EMBED = 0.12
SOIL_C = None          # the soil texture already carries its natural colour
SAND_C = None          # ... and so does the sand texture
EDGE_C = "#8d7a5f"     # weathered board of the bed curbs
GRAVEL_C = "#a9a49a"
CLOTH_C = ["#c7c0b0", "#8fa3b0", "#a8695c", "#9aa39b", "#7f8c94", "#b5ad9c"]

_SF = {}


def _cls(x, y):
    sf = _SF.get("s")
    if sf is None:
        sf = _SF["s"] = surfaces(CELL)
    for k, g in sf.items():
        if g is not None and shapely.covers(g, Point(x, y)):
            return k
    return None


_DZ = {"pavement": 0.13, "path_paved": 0.13, "cycleway": 0.13, "steps": 0.13,
       "path_unpaved": 0.02, "grass": 0.06, "yard": 0.06, "wood": 0.06,
       "playground": 0.06, "flowerbed": 0.06, "pitch": 0.06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _free(x, y, polys):
    if R.in_lane(x, y):
        return False
    c = _cls(x, y)
    if c in _BLOCK:
        return False
    for poly in polys:
        if poly.buffer(-0.3).contains(Point(x, y)):
            return False
    return True


def _bed_free(cx, cy, ang, L, Wd, polys):
    """A bed (and its curb) only stands where no corner touches a wall or the lane."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x = cx + u * L / 2 * c - v * Wd / 2 * s
        y = cy + u * L / 2 * s + v * Wd / 2 * c
        if not _free(x, y, polys):
            return False
    return True


def _path(m, pts, width=PATH_W, mat="soil", dz=0.10, color=SOIL_C):
    f = lambda xs, ys: ground(xs, ys) + dz
    m.ribbon(mat, pts, width, f, color=color)


def _pad(m, ring, dz=PAD_DZ, mat="paving_slab", color=None):
    m.drape(mat, shapely.Polygon(ring), dz, 3.0, color=color)


def _bed(m, cx, cy, ang, L, Wd, dz=BED_H, mat="soil", color=SOIL_C, edge=False):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    ring = [(cx + u * L / 2 * c - v * Wd / 2 * s, cy + u * L / 2 * s + v * Wd / 2 * c)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.drape(mat, shapely.Polygon(ring), dz, 2.0, color=color)
    if edge:
        # low wooden curb so the bed reads as a tended plot, not a stain on the grass
        zg = ground(cx, cy)
        for i in range(4):
            _seg(m, "wood", ring[i], ring[(i + 1) % 4], zg - EMBED, zg + dz + 0.06, 0.06, EDGE_C)


def _seg(m, mat, p, q, z0, z1, t, color=None):
    w = Wall(p, q, z0, z1)
    m.block(mat, w, 0.0, EMBED, w.L, z1 - z0 - EMBED, -t / 2, t / 2, color, back=True)
    return w


def _wire_fence(m, pts, polys):
    """Low wire fence: concrete posts, two wires, both sides; skips what a car drives on."""
    ln = LineString(pts)
    n = max(2, int(round(ln.length / 2.6)))
    P = [(q.x, q.y) for q in (ln.interpolate(t, normalized=True) for t in np.linspace(0, 1, n + 1))]
    for i in range(n):
        a, c = np.asarray(P[i]), np.asarray(P[i + 1])
        mid = (a + c) / 2
        if not _free(mid[0], mid[1], polys):
            continue
        if i % 2 == 0 or i == n - 1:
            z0 = ground(mid[0], mid[1]) - EMBED
            _seg(m, "concrete", mid, mid, z0, z0 + EMBED + POST_H, POST_W, "#b3aea2")
        for wz in WIRE_Z:
            za, zc = ground(a[0], a[1]) + wz, ground(c[0], c[1]) + wz
            for s in (-1, 1):
                m.quad("metal_dark", (a[0], a[1], za), (c[0], c[1], za),
                       (c[0], c[1], za + 0.03), (a[0], a[1], za + 0.03), None,
                       uv=[(0, 0), (1, 0), (1, 1), (0, 1)] if s > 0 else [(1, 0), (0, 0), (0, 1), (1, 1)])


def _clothes(m, base, dv, polys, r):
    """Two poles, one wire, a few cloths: the courtyard line of a Lyulin block."""
    base = np.asarray(base, float)
    dv = np.asarray(dv, float)
    dv = dv / (np.linalg.norm(dv) or 1)
    for u in (-1.6, 1.6):
        p = base + dv * u
        if not _free(p[0], p[1], polys):
            return
        z0 = ground(p[0], p[1]) - EMBED
        _seg(m, "metal", p, p, z0, z0 + EMBED + 1.8, 0.06, "#9a9c96")
    za = ground(base[0], base[1]) + 1.72
    m.quad("metal_dark", (base[0] - dv[0] * 1.6, base[1] - dv[1] * 1.6, za),
           (base[0] + dv[0] * 1.6, base[1] + dv[1] * 1.6, za),
           (base[0] + dv[0] * 1.6, base[1] + dv[1] * 1.6, za + 0.015),
           (base[0] - dv[0] * 1.6, base[1] - dv[1] * 1.6, za + 0.015))
    for k in range(3):
        t = -1.0 + k * 1.0
        c0 = base + dv * t
        zc = ground(c0[0], c0[1]) + 1.20
        m.quad("fabric", (c0[0] - dv[0] * 0.25, c0[1] - dv[1] * 0.25, zc),
               (c0[0] + dv[0] * 0.25, c0[1] + dv[1] * 0.25, zc),
               (c0[0] + dv[0] * 0.25, c0[1] + dv[1] * 0.25, zc - 0.65),
               (c0[0] - dv[0] * 0.25, c0[1] - dv[1] * 0.25, zc - 0.65),
               r.choice(CLOTH_C))


# worn paths: pavement -> block doors, courtyard links, garden and school corner
_PATHS = [
    ([(-2136.0, 3684.0), (-2136.5, 3676.0), (-2137.0, 3669.0)], PATH_W),      # bl. 730
    ([(-2053.0, 3694.0), (-2053.5, 3680.0), (-2054.0, 3662.0)], PATH_W),      # bl. 729
    ([(-2149.0, 3751.5), (-2130.0, 3747.0), (-2114.0, 3740.0)], 1.0),         # 726 -> 738 doors
    ([(-2149.0, 3752.0), (-2170.0, 3748.0), (-2192.0, 3744.0), (-2222.0, 3740.0)], PATH_W),
    ([(-2141.0, 3776.0), (-2133.0, 3775.0), (-2131.5, 3773.0)], 0.8),         # small house
    ([(-2024.0, 3686.0), (-2012.0, 3684.0), (-2006.0, 3682.0)], PATH_W),      # kindergarten
    ([(-2029.0, 3730.0), (-2040.0, 3742.0), (-2052.0, 3752.0)], 1.0),         # school gate into the yard
    ([(-2109.0, 3710.0), (-2105.0, 3700.0), (-2103.0, 3691.0)], PATH_W),      # bl. 738 south door
]
_GARDEN = [(-2146.0, 3761.0), (-2200.0, 3753.0), (-2246.0, 3746.0)]           # allotment centre line


def build(cell, m, lod):
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    for _p in polys:
        shapely.prepare(_p)
    r = rng(CELL, "c26")

    # everything is clipped to this cell: the garden and the west path run on into the next cell
    inner = shapely.box(*D.cells[CELL]["bounds"]).buffer(-1.0)

    def _clip(pts):
        g = shapely.LineString(pts).intersection(inner)
        if g.is_empty:
            return []
        if g.geom_type == "MultiLineString":
            g = max(g.geoms, key=lambda l: l.length)
        return list(g.coords)

    for pts, w in _PATHS:
        cp = _clip(pts)
        if len(cp) >= 2:
            _path(m, cp, w)
    gpts = _clip(_GARDEN)
    if len(gpts) >= 2:
        _path(m, gpts, GARD_W, mat="gravel", dz=0.09, color=GRAVEL_C)

    # paved aprons: the convenience kiosk and the two transformer huts
    for bid, buf in (("w26668858", 2.2), ("w26665813", 1.4), ("w26650407", 1.4)):
        b = D.by_id[bid]
        g = shapely.Polygon(b.ring).buffer(buf, join_style=2)
        m.drape("gravel" if bid != "w26668858" else "paving_slab", g, 0.12 if bid != "w26668858" else PAD_DZ, 3.0,
                color=GRAVEL_C if bid != "w26668858" else None)

    # flower beds at the street corners and in the courtyard
    for cx, cy, ang in ((-2131.0, 3682.0, 8), (-2118.0, 3741.0, 8), (-2054.0, 3692.0, 12), (-2136.0, 3770.0, 0)):
        if _bed_free(cx, cy, ang, 3.2, 1.0, polys):
            _bed(m, cx, cy, ang, 3.2, 1.0, edge=True)

    if lod >= 1:
        return

    # allotment garden: beds in two rows, inner path, low wire fence on both long sides
    ln = LineString(gpts) if len(gpts) >= 2 else None

    def _pt(t):
        q = ln.interpolate(t, normalized=True)
        return np.array([q.x, q.y])

    if ln is not None:
        for t in np.linspace(0.06, 0.94, 9):
            p = _pt(t)
            d = _pt(min(t + 0.02, 1.0)) - _pt(max(t - 0.02, 0.0))
            ang = math.degrees(math.atan2(d[1], d[0]))
            side = 2.1 if (int(t * 100) % 2) else -2.1
            nv = np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))])
            cx, cy = p[0] + nv[0] * side, p[1] + nv[1] * side
            if _bed_free(cx, cy, ang, 5.0, 1.1, polys):
                _bed(m, cx, cy, ang, 5.0, 1.1, dz=0.16, edge=True)
        for off in (3.1, -3.1):
            side_pts = []
            for t in np.linspace(0, 1, 12):
                p = _pt(t)
                d = _pt(min(t + 0.02, 1.0)) - _pt(max(t - 0.02, 0.0))
                d = d / (np.linalg.norm(d) or 1)
                nv = np.array([-d[1], d[0]])
                side_pts.append((p[0] + nv[0] * off, p[1] + nv[1] * off))
            _wire_fence(m, side_pts, polys)

    # sand boxes: kindergarten yard and the courtyard by bl. 738
    for cx, cy in ((-2003.0, 3678.5), (-2104.0, 3704.0)):
        if not _free(cx, cy, polys):
            continue
        _bed(m, cx, cy, 0, 3.4, 2.4, dz=0.10, mat="sand", color=SAND_C)
        for u, v, L, Wd in ((0, 1.25, 3.6, 0.10), (0, -1.25, 3.6, 0.10), (1.75, 0, 0.10, 2.6), (-1.75, 0, 0.10, 2.6)):
            z0 = ground(cx + u, cy + v) - EMBED
            w = Wall((cx + u - (L / 2 if Wd > 0.5 else Wd / 2), cy + v - (Wd / 2 if L > 0.5 else L / 2)),
                     (cx + u + (L / 2 if Wd > 0.5 else Wd / 2), cy + v + (Wd / 2 if L > 0.5 else L / 2)), z0, z0 + EMBED + 0.22)
            m.block("wood", w, 0, 0, w.L, 0.22, -0.05, 0.05, "#8d7a5f", back=True)

    # clothes lines: the small house yard and between bl. 726 and 738
    _clothes(m, (-2128.0, 3772.0), (1.0, 0.1), polys, r)
    _clothes(m, (-2122.0, 3744.0), (0.3, 1.0), polys, r)


def place(cell):
    """Benches, bins and shrubs where the data names nothing."""
    if cell != CELL:
        return
    polys = [b.poly() for b in D.buildings if b.get("cell") == CELL]
    spots = [
        ("furniture/bench", -2140.0, 3676.0, 180, 0.06),
        ("furniture/bench_iron", -2128.0, 3744.0, 20, 0.06),
        ("furniture/bench", -2050.0, 3690.0, 200, 0.06),
        ("furniture/bench", -2134.0, 3777.0, 170, 0.06),
        ("furniture/bench_iron", -2149.0, 3757.0, 200, 0.06),
        ("furniture/bin_steel", -2137.5, 3685.5, 0, 0.13),
        ("furniture/bin_steel", -2126.0, 3741.0, 0, 0.06),
        ("furniture/bin_steel", -2052.0, 3692.5, 0, 0.06),
        ("furniture/picnic_table", -2152.0, 3758.0, 30, 0.06),
        ("trees/shrub", -2160.0, 3752.0, 0, 0.06),
        ("trees/shrub", -2182.0, 3749.0, 0, 0.06),
        ("trees/shrub", -2194.0, 3741.0, 0, 0.06),
        ("trees/shrub", -2120.0, 3746.0, 0, 0.06),
        ("trees/shrub", -2000.0, 3676.0, 0, 0.06),
        ("trees/shrub", -2010.0, 3679.0, 0, 0.06),
        ("trees/shrub_b", -2133.0, 3768.0, 0, 0.06),
    ]
    for name, x, y, rot, dz in spots:
        if not _free(x, y, polys):
            continue
        yield name, x, y, ground(x, y) + dz, rot, 1.0