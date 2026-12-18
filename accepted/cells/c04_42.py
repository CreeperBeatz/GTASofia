"""c04_42 - north edge of Obelya 1 (Обеля 1), beside the Bakerna fabrika cemetery park.

The cell is a seam between three things: the cemetery park in the SE (paved walks and
cypresses just outside, broadleaf park trees inside), a small commercial yard in the NW
with two one-storey village houses, a shed and a gravel drive, and unpaved tracks that
loop between them. What the shared modules leave empty here: the cemetery boundary fence
with its gate, the two home plots' fences and gates, the worn dirt paths people actually
take (drive -> doors, track -> cemetery gate, track -> bench), the bench and bin where
the track bends, and the yard clutter: clothes line, wood stack, gravel apron at the
shed, a parked car or two on the drive, a waste container off the track.
lod 1 draws nothing (budget 2500): the fences read only close up.
"""
import math
import numpy as np
from shapely.geometry import LineString, Polygon

from ks import D, ground, rng, cell_box

CELL = "c04_42"

POST, RAIL, BAR = "#b2aea5", "#7d8388", "#666c72"      # concrete post, galvanised rail / bars
PANEL, CAP = "#b7b3a9", "#b5b1a8"                      # concrete yard panel + cap
WOOD = ("#98826a", "#8b765e", "#a18d73")
CLOTH = ("#a5504a", "#4a6a8a", "#d8d2c4", "#7c7e6a")   # washed-out sheets on the line

GATE = (-866.6, 6844.3)          # gate in the cemetery fence, where the worn path crosses
GATE_R = 1.7


# --------------------------------------------------------------------- small helpers
def _box_at(m, mat, x, y, z, dx, dy, h, rot, color):
    m.box(mat, (x, y, z + h / 2), (dx, dy, h), rot, color)


def _pieces(p, q, step=2.5):
    """Piece centres of a run, walking p->q in ~step m."""
    n = max(1, int(math.dist(p, q) / step))
    ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for i in range(n):
        a = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
        b = (p[0] + (q[0] - p[0]) * (i + 1) / n, p[1] + (q[1] - p[1]) * (i + 1) / n)
        yield (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, ang, b[0] - a[0], b[1] - a[1]


def _fence_run(m, p, q, kind="metal", h=1.5, gap=None):
    """One fence run p->q. metal: posts + two rails + bars; panel: concrete slabs + caps + posts."""
    if math.dist(p, q) < 0.4:
        return
    for x, y, ang, dx, dy in _pieces(p, q):
        if gap is not None and math.dist((x, y), gap) < GATE_R:
            continue
        L = math.hypot(dx, dy)
        z = ground(x, y)
        if kind == "metal":
            px, py = x - dx / L * (L / 2 - .07), y - dy / L * (L / 2 - .07)
            _box_at(m, "concrete", px, py, z, .14, .14, h + .12, ang, POST)
            _box_at(m, "metal", x, y, z + h - .14, L, .06, .06, ang, RAIL)
            _box_at(m, "metal", x, y, z + h * .55, L, .05, .05, ang, RAIL)
            nb = max(2, int(round(L / 0.28)))            # palisade bars ~28 cm apart
            for i in range(nb + 1):
                t = (i + .5) / (nb + 1) - .5
                bx, by = x + dx * t, y + dy * t
                if gap is None or math.dist((bx, by), gap) > 1.0:
                    _box_at(m, "metal_dark", bx, by, z + .12, .05, .05, h - .32, ang, BAR)
        else:
            shade = (PANEL, "#aca89d", "#c1bdb2")[(int(abs(x) * 7) + int(abs(y) * 7)) % 3]
            _box_at(m, "concrete_panel", x, y, z, L, .1, h, ang, shade)
            _box_at(m, "concrete", x, y, z + h, L, .16, .06, ang, CAP)
            _box_at(m, "concrete", x - dx / L * (L / 2 - .09), y - dy / L * (L / 2 - .09), z, .18, .18, h + .14, ang, POST)


def _gate_leaves(m, p, q, h=1.5, ll=1.4):
    """Two bar leaves standing in a fence gap; the second one left open."""
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    deg = math.degrees(ang)
    leaf = (p, (p[0] + math.cos(ang) * ll, p[1] + math.sin(ang) * ll), deg)
    oa = ang + math.pi - math.radians(30)
    leaf2 = (q, (q[0] + math.cos(oa) * ll, q[1] + math.sin(oa) * ll), math.degrees(oa))
    for (hx, hy), (ex, ey), rot in (leaf, leaf2):
        z = ground(hx, hy)
        for t in np.linspace(.06, .98, max(4, int(ll / 0.22))):
            _box_at(m, "metal_dark", hx + (ex - hx) * t, hy + (ey - hy) * t, z + .1, .05, .05, h - .18, rot, BAR)
        _box_at(m, "metal", (hx + ex) / 2, (hy + ey) / 2, z + h - .08, math.dist((hx, hy), (ex, ey)), .07, .07, rot, RAIL)
        _box_at(m, "metal", (hx + ex) / 2, (hy + ey) / 2, z + .45, math.dist((hx, hy), (ex, ey)), .06, .06, rot, RAIL)
    for (hx, hy) in (p, q):
        _box_at(m, "concrete", hx, hy, ground(hx, hy), .18, .18, h + .3, deg, POST)


# --------------------------------------------------------------------- the cell itself
def build(cell, m, lod):
    if lod != 0:
        return
    rng(cell, "details")
    B = cell_box(cell)

    # ---- worn dirt paths: where feet, not the plan, decide (they stop at the drive's lane edge)
    paths = [
        ([(-976.0, 6976.8), (-975.0, 6974.0), (-974.5, 6971.5)], 1.0),   # foot of the gravel drive -> house 1
        ([(-969.5, 6993.5), (-966.0, 6990.0), (-962.0, 6986.5), (-960.9, 6985.3)], 1.0),  # drive end -> house 2 gate
        ([(-893.0, 6854.0), (-884.0, 6850.0), (-874.0, 6846.5), (-867.5, 6844.9)], 1.3),  # track -> cemetery gate
        ([(-909.0, 6879.0), (-905.5, 6877.6), (-902.0, 6876.5)], 0.9),   # track bend -> under the trees
    ]
    for pts, w in paths:
        m.drape("soil", LineString(pts).buffer(w / 2, cap_style=2), dz=0.02, step=2, color="#d3c8b4")

    # ---- the two home plots: low fences. The gravel drive (lane) cuts across plot 1's
    # north strip and ends at plot 2's corner, so the fences stop at the lane buffer and
    # the openings, not gates across it, are where the cars come in.
    _fence_run(m, (-982.6, 6961.8), (-982.6, 6978.8), "metal", 1.45)
    _fence_run(m, (-972.8, 6978.8), (-969.5, 6978.8), "metal", 1.45)
    _fence_run(m, (-969.5, 6978.8), (-969.5, 6961.8), "metal", 1.45)
    _fence_run(m, (-969.5, 6961.8), (-982.6, 6961.8), "metal", 1.45)
    _gate_leaves(m, (-972.8, 6978.8), (-972.8, 6976.4), 1.4, 1.4)     # one leaf left open
    _fence_run(m, (-970.2, 6992.6), (-970.2, 6999.4), "panel", 1.5)
    _fence_run(m, (-970.2, 6999.4), (-965.2, 6999.4), "panel", 1.5)
    _fence_run(m, (-958.6, 6999.4), (-951.4, 6999.4), "panel", 1.5)   # the house itself crosses the cell line
    _fence_run(m, (-951.4, 6999.4), (-951.4, 6985.1), "panel", 1.5)
    _fence_run(m, (-951.4, 6985.1), (-959.6, 6985.1), "panel", 1.5)
    _fence_run(m, (-962.0, 6985.1), (-970.2, 6985.1), "panel", 1.5)
    _gate_leaves(m, (-959.6, 6985.1), (-962.0, 6985.1), 1.4, 1.1)

    # ---- cemetery boundary: post-and-bar fence along the mapped ring, gate where the path crosses
    cem = [a for a in D.areas if a["kind"] == "landuse=cemetery"]
    if cem:
        bd = Polygon(cem[0]["ring"]).boundary.intersection(B)
        for g in (bd.geoms if bd.geom_type == "MultiLineString" else [bd]):
            if g.is_empty or g.length < 3:
                continue
            pts = list(g.coords)
            for p, q in zip(pts[:-1], pts[1:]):
                a = LineString([p, q])
                n = max(1, int(a.length / 2.5))
                for i in range(n):
                    s, t = a.interpolate(a.length * i / n), a.interpolate(a.length * (i + 1) / n)
                    _fence_run(m, (s.x, s.y), (t.x, t.y), "metal", 1.55, gap=GATE)
        c0, d = GATE, np.array([0.73, 0.68]) / np.hypot(.73, .68)
        _gate_leaves(m, tuple(c0 - d * 1.5), tuple(c0 + d * 1.5), 1.5, 1.45)

    # ---- yard clutter: gravel apron on the open side of the shed, wood stack beside it
    ring = [(-925.29, 6933.31), (-918.41, 6930.66), (-917.16, 6933.89), (-924.03, 6936.55)]
    p, q = ring[0], ring[1]
    d = np.array([q[0] - p[0], q[1] - p[1]])
    d /= np.hypot(*d)
    n = np.array([d[1], -d[0]])                       # the side facing the open yard
    apron = Polygon([tuple(np.array(p) + n * 1.4), tuple(np.array(q) + n * 1.4),
                     tuple(np.array(q) + n * 4.6), tuple(np.array(p) + n * 4.6)])
    m.drape("gravel", apron, dz=0.015, step=2, color="#ded8cc")
    ang = math.degrees(math.atan2(d[1], d[0]))
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    wx, wy = -923.5, 6937.6                           # wood stack clear of the shed's north wall
    z0 = ground(wx, wy)
    for u in (-.65, 0, .65):
        m.box("wood", (wx + u * ca, wy + u * sa, z0 + .175), (1.2, .42, .35), ang, WOOD[0])
    for u in (-.32, .32):
        m.box("wood", (wx + u * ca, wy + u * sa, z0 + .525), (1.2, .42, .35), ang, WOOD[1])
    m.box("metal_dark", (-914.6, 6935.6, ground(-914.6, 6935.6) + .3), (.9, .9, .6), ang + 12, "#7d6b55")

    # ---- clothes line in the first plot: posts, a sagging line, a few sheets
    p0, p1 = (-975.0, 6965.6), (-971.4, 6968.2)
    z0, z1 = ground(*p0), ground(*p1)
    for (px, py) in (p0, p1):
        m.tube("wood", [(px, py, ground(px, py)), (px, py, ground(px, py) + 2.1)], .045, 5, WOOD[1])
    line = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t,
             z0 + (z1 - z0) * t + 2.05 - .18 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 9)]
    m.tube("pvc", line, .012, 4, "#d8d4c6")
    for t, col in ((.28, CLOTH[0]), (.55, CLOTH[2]), (.8, CLOTH[1])):
        x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        z = z0 + (z1 - z0) * t + 2.03 - .18 * math.sin(math.pi * t)
        m.quad("fabric", (x - .34, y, z), (x + .34, y, z), (x + .31, y, z - .95), (x - .31, y, z - .95), col)
    return m


def place(cell):
    g = ground
    yield "furniture/bench_iron", -908.0, 6877.0, g(-908.0, 6877.0), -45, 1
    yield "furniture/bin_steel", -906.8, 6876.2, g(-906.8, 6876.2), -45, 1
    yield "furniture/bench", -920.6, 6982.4, g(-920.6, 6982.4), 150, 1
    yield "furniture/container_green", -956.5, 6959.3, g(-956.5, 6959.3), 45, 1
    yield "furniture/trashbag", -954.9, 6958.2, g(-954.9, 6958.2), 0, 1
    yield "trees/shrub_b", -981.0, 6963.4, g(-981.0, 6963.4), 20, 1.0
    yield "trees/fruit", -981.4, 6976.3, g(-981.4, 6976.3), 0, 1.0
    yield "trees/shrub", -960.0, 6986.2, g(-960.0, 6986.2), 0, 1.0
    yield "trees/shrub", -956.2, 6986.2, g(-956.2, 6986.2), 60, .9
    yield "vehicles/hatch", -992.5, 6985.2, g(-992.5, 6985.2), -35.7, 1
    yield "vehicles/wagon", -977.2, 6986.3, g(-977.2, 6986.3), 57.5, 1