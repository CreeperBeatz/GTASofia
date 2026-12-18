"""c-10_-1, Gardova glava West: the old village quarter south of Knyazheska str.
Low plaster and brick houses with tile roofs among orchard trees, garage rows,
one cobbled street (Evliya Chelebi), an open car park at the east edge.
This file fills what the generic modules leave empty: worn dirt paths from the
house doors to the pavement, clothes lines in the yards, small fenced kitchen
gardens, a bench and bins where people actually stop, trash bags by the containers.
"""
import math
from shapely.geometry import Point
from ks import D, ground, rng, surfaces
from ks import roads as R
from ks import kit

CELL = "c-10_-1"
PATH_W = 1.2          # worn path width
CLOT = ["#c8d4dc", "#d8c9ab", "#b8c4cc", "#c9b8a8", "#a8b8c8"]      # faded sheets on the line
WIRE = "#6f6a62"

_SF = None
_ORDER = ("building", "carriageway", "tram_bed", "water", "cut", "pavement",
          "path_paved", "path_unpaved", "parking", "pitch", "playground",
          "flowerbed", "wood", "grass", "bare", "industrial", "yard")


def _cls(x, y, sf):
    """Ground class under a point, None outside the mapped areas."""
    p = Point(x, y)
    for k in _ORDER:
        g = sf.get(k)
        if g is not None and g.contains(p): return k
    return None


def _free(x, y, sf):
    """Yard ground a person or a post may stand on: not a road, not a building."""
    return _cls(x, y, sf) in ("yard", "grass", "bare", "path_unpaved") and not R.in_lane(x, y)


def _gz(x, y, sf):
    """Surface height to stand on."""
    k = _cls(x, y, sf)
    z = float(ground(x, y))
    if k in ("pavement", "path_paved", "cycleway"): return z + .13
    if k in ("yard", "grass", "wood", "playground", "pitch", "flowerbed"): return z + .06
    if k in ("bare", "industrial", "path_unpaved"): return z + .02
    return z


def _post(m, x, y, h, sf, r=.045):
    z = _gz(x, y, sf)
    m.tube("wood", [(x, y, z - .1), (x, y, z + h)], r, 5)


def _rail(m, a, b, z, t=.05, color=WIRE):
    """A thin horizontal rail/line between two plan points at height z."""
    m.box("metal_dark", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z),
          (max(1e-3, math.hypot(b[0] - a[0], b[1] - a[1])), t, t),
          rot=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), color=color)


def _clothes_line(m, x, y, ang, ln, r, sf):
    """Two wooden posts and a line with a few faded sheets, in a yard."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    a = (x - ca * ln / 2, y - sa * ln / 2); b = (x + ca * ln / 2, y + sa * ln / 2)
    if not (_free(a[0], a[1], sf) and _free(b[0], b[1], sf) and _free(x, y, sf)): return
    z = _gz(x, y, sf)
    _post(m, a[0], a[1], 2.0, sf); _post(m, b[0], b[1], 2.0, sf)
    m.tube("metal_dark", [(a[0], a[1], z + 1.92), (b[0], b[1], z + 1.92)], .012, 4)
    for i in range(3):
        t = .25 + .25 * i
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        w = .7 + .2 * r.random()
        ox, oy = sa * .12, -ca * .12                        # wind bulge, faces (sa,-ca)
        m.quad("fabric",
               (px + ca * w / 2, py + sa * w / 2, z + 1.9),
               (px - ca * w / 2, py - sa * w / 2, z + 1.9),
               (px - ca * w / 2 + ox, py - sa * w / 2 + oy, z + .9),
               (px + ca * w / 2 + ox, py + sa * w / 2 + oy, z + .9),
               color=CLOT[int(r.random() * len(CLOT))])


def _garden(m, x, y, ang, w, h, r, sf):
    """A small kitchen garden fenced with posts and two wires, soil and rows inside."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    cs = [(x + u * ca * w / 2 - v * sa * h / 2, y + u * sa * w / 2 + v * ca * h / 2)
          for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if not all(_free(px, py, sf) for px, py in cs): return
    z = _gz(x, y, sf)
    m.quad("soil", (cs[0][0], cs[0][1], z + .03), (cs[1][0], cs[1][1], z + .03),
           (cs[2][0], cs[2][1], z + .03), (cs[3][0], cs[3][1], z + .03), color="#8a7a64")
    n = max(2, int(w / 2.2))
    for i in range(n + 1):
        t = i / n
        for side in (0, 1):                                  # two long sides, posts at every t
            p, q = cs[side], cs[side + 1]
            _post(m, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, .95, sf, r=.035)
        for side in (2, 3):                                  # short sides, only between corners
            if i in (0, n): continue
            p, q = cs[side], cs[(side + 1) % 4]
            _post(m, p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, .95, sf, r=.035)
    for zz in (.55, .9):
        for i in range(4):
            _rail(m, cs[i], cs[(i + 1) % 4], z + zz, t=.03)
    for t in (.35, .65):                                     # two low rows of greens
        row = [(cs[0][0] + (cs[1][0] - cs[0][0]) * .08 - sa * (t - .5) * h * .8,
                cs[0][1] + (cs[1][1] - cs[0][1]) * .08 + ca * (t - .5) * h * .8),
               (cs[0][0] + (cs[1][0] - cs[0][0]) * .92 - sa * (t - .5) * h * .8,
                cs[0][1] + (cs[1][1] - cs[0][1]) * .92 + ca * (t - .5) * h * .8)]
        kit.hedge(m, row, [z + .05, z + .05], .35, 0, r, half=.22)


def build(cell, m, lod):
    if lod > 0: return                      # far away the village reads as roofs and trees
    global _SF
    sf = _SF = surfaces(cell)
    r = rng(cell, "yards")

    # ---- worn dirt paths from the house wall towards the pavement ----
    for b in D.in_cell("buildings", cell):
        ring = b.ring
        for i, e in enumerate(b.edges):
            if not e.get("road") or (e.get("road_dist") or 99) > 14: continue
            p, q = ring[i], ring[(i + 1) % len(ring)]
            dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy)
            if L < 2: continue
            nx, ny = dy / L, -dx / L                        # outward normal (ring is ccw)
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            pts = [(mx + nx * .5, my + ny * .5)]
            t = .5
            while t < 10:
                t += .6
                x, y = mx + nx * t, my + ny * t
                if not _free(x, y, sf): break
                pts.append((x, y))
            if len(pts) < 3: continue
            for a, b2 in zip(pts, pts[1:]):
                ax, ay = b2[0] - a[0], b2[1] - a[1]; al = math.hypot(ax, ay) or 1
                px, py = -ay / al * PATH_W / 2, ax / al * PATH_W / 2
                za, zb = _gz(a[0], a[1], sf) + .01, _gz(b2[0], b2[1], sf) + .01
                m.quad("soil", (a[0] - px, a[1] - py, za), (b2[0] - px, b2[1] - py, zb),
                       (b2[0] + px, b2[1] + py, zb), (a[0] + px, a[1] + py, za),
                       color="#a99a83" if r.random() < .5 else "#9c8f7c")

    # ---- clothes lines in yards, away from the roads ----
    for x, y, ang in ((-3775, -1715, 0), (-3769, -1745, 90), (-3769, -1775, 150),
                      (-3663.5, -1750.5, 100), (-3668.5, -1761.5, 120)):
        _clothes_line(m, x, y, ang, 5.0, r, sf)

    # ---- three small kitchen gardens fenced with wire ----
    _garden(m, -3763, -1760, 10, 6.0, 4.0, r, sf)
    _garden(m, -3751, -1730, 100, 6.0, 4.0, r, sf)
    _garden(m, -3760, -1694, 15, 5.0, 3.5, r, sf)


def place(cell):
    """A few things people leave in the open: bench and bins by the bus stop,
    a container and trash bags by the garage row, a table in a yard."""
    z1 = _gz(-3669.5, -1787.5, surfaces(cell)); yield "furniture/bench_iron", -3669.5, -1787.5, z1, -34, 1.0
    z2 = _gz(-3673, -1792, surfaces(cell)); yield "furniture/bin_steel", -3673, -1792, z2, 55, 1.0
    z3 = _gz(-3751, -1781, surfaces(cell)); yield "furniture/container_green", -3751, -1781, z3, 35, 1.0
    yield "furniture/trashbag", -3749.6, -1780.2, z3, 0, 1.0
    yield "furniture/trashbag", -3752.2, -1779.8, z3, 0, .9
    z4 = _gz(-3702, -1783.5, surfaces(cell)); yield "furniture/picnic_table", -3702, -1783.5, z4, 20, 1.0
    z5 = _gz(-3707, -1782.5, surfaces(cell)); yield "furniture/bench_flat", -3707, -1782.5, z5, 110, 1.0
    z6 = _gz(-3663.5, -1762.5, surfaces(cell)); yield "furniture/bin_steel", -3663.5, -1762.5, z6, 100, 1.0