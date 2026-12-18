"""Streets and courtyards of c32_21 (Hadzhi Dimitar, south-west of the quarter): the
cobblestone Васил Петлешков with its old shops and the two restaurants, the big
socialist-era workshop yard behind the viaduct cutting line, and the pocket of one-storey
village houses on Кап. Георги Мамарчев with their gardens and clothes lines.

The two big workshops (Дърворезба on Petleshkov, the transport depot on the service road)
stand on sloping sites, so the shared utility hall leaves its door holes empty there;
this file sets doors:false and mounts the roller shutters itself, adds the gravel aprons
the trucks stand on, the two mapped graffiti murals as paint on the workshop walls, and
gardens behind the village houses."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, LineString, Polygon, box
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

# ---- levels and colours ----------------------------------------------------
GRAVEL_Z = 0.085       # above the terrain's yard patches
SOIL_Z = 0.06
SLATE = ("#8a8f8c", "#77857b", "#8b8274", "#7c8286", "#96897a")   # shutter steel, muted
GRAVEL_TINTS = ("#c8c4bc", "#b8b4ac", "#b0aca4")
WOOD = "#7a6248"
WOOD2 = "#8a7256"
WIRE = "#8f9498"
SOILC = "#5d5346"
ROW = "#556e3e"
HEDGE = "#4e6a42"
FLOWER = ("#a8543f", "#c9a83f", "#7d5a8c", "#b86a4a")
CLOTH = ("#c8c2b4", "#a9b4c0", "#b06a52", "#7d8d9c", "#c9b45f", "#8a9478")
MURAL = (("#8c4a3c", "#3f6a72", "#c9a83f"),     # dull brick / teal / ochre stripes,
         ("#5b6d8c", "#a8543f", "#77857b"),     # the mapped graffiti, not photo pixels
         ("#7d5a8c", "#c05a6a", "#4e6a42"))

BX = cell_box("c32_21")
CELL = box(*BX.bounds)
SF = surfaces("c32_21")
BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")


def _cls(x, y):
    p = Point(x, y)
    for k in BLOCK:
        g = SF.get(k)
        if g is not None and g.covers(p):
            return k
    for k, g in SF.items():
        if k not in BLOCK and g is not None and g.covers(p):
            return k
    return None


def _inb(x, y, k=0.5):
    return BX.bounds[0] + k < x < BX.bounds[2] - k and BX.bounds[1] + k < y < BX.bounds[3] - k


def _wall_of(b, i):
    """The Wall object of edge i, as the arch modules build it."""
    ring = b["ring"]
    return Wall(ring[i], ring[(i + 1) % len(ring)], b.z0, b.z1)


def _door(m, b, ei, u, wd, h, color, r, lod):
    """Roller shutter on edge ei at distance u, bottom at ground level.
    v is measured from the wall bottom (b.z0), so the door starts at zg - z0."""
    w = _wall_of(b, ei)
    p = w.at(u + wd / 2, 0, 0)
    v0 = float(ground(p[0], p[1])) - b.z0      # local ground, the sites slope up to 0.8 m
    if u + wd > w.L - 0.3:
        return
    # concrete surround: two jambs and a lintel, standing 12 cm proud
    m.block("concrete", w, u - 0.14, v0 - 0.02, 0.14, h + 0.16, 0.01, 0.13, "#9c988e")
    m.block("concrete", w, u + wd, v0 - 0.02, 0.14, h + 0.16, 0.01, 0.13, "#9c988e")
    m.block("concrete", w, u - 0.14, v0 + h, wd + 0.28, 0.14, 0.01, 0.13, "#a5a199")
    # leaf: base panel + slat bands, all 3 cm clear of the wall
    m.panel("pvc", w, u, v0, wd, h, 0.03, _tint(color, 0.85))
    k = max(5, int(h / 0.42))
    for i in range(k):
        m.panel("pvc", w, u + 0.02, v0 + i * h / k + h / k * 0.08, wd - 0.04, h / k * 0.8, 0.045,
                _tint(color, 1.12 if i % 2 else 0.9))
    m.block("metal_dark", w, u, v0, wd, 0.12, 0.05, 0.1, "#43474a")     # bottom bar
    if lod == 0:
        m.block("metal_dark", w, u + wd / 2 - 0.1, v0 + 0.18, 0.2, 0.06, 0.05, 0.09, "#3f4245")


def _tint(hexcolor, f):
    c = [int(hexcolor[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join("%02x" % max(0, min(255, int(v * f))) for v in c)


def _mural(m, b, ei, u0, u1, pal, r, lod):
    """Painted mural on the wall: flat colour fields 3 cm proud, reads as paint, never
    over a door. Uneven top edges like real sprayed colour-blocks."""
    w = _wall_of(b, ei)
    p = w.at((u0 + u1) / 2, 0, 0)
    v0 = float(ground(p[0], p[1])) - b.z0 + 0.15
    n = len(pal)
    for i in range(n):
        ua, ub = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        m.panel("concrete_panel", w, ua + 0.05, v0 + r.uniform(0, 0.12), ub - ua - 0.1,
                1.7 - r.uniform(0, 0.55), 0.03, pal[i])


def _apron(m, b, ei, u0, u1, r, lod, wide=1.5):
    """Worn gravel strip along a wall from u0 to u1, pushed `wide` metres out.
    Sits above the pavement (0.13) where the wall faces a street, so it stays visible."""
    w = _wall_of(b, ei)
    n = w.n
    a = np.array(w.at(u0, 0, 0)[:2]) + n * 0.2
    c = np.array(w.at(u1, 0, 0)[:2]) + n * 0.2
    g = LineString([a, c]).buffer(wide, cap_style=2, join_style=2).difference(Polygon(b["ring"]))
    g = g.intersection(CELL)
    if g.is_empty:
        return
    x0, y0, x1, y1 = g.bounds
    step = 4.0 if lod == 0 else 8.0
    for i in range(max(1, int((x1 - x0) // 9))):
        q = g.intersection(box(x0 + 9.0 * i, y0 - 1, x0 + 9.0 * (i + 1), y1 + 1))
        if not q.is_empty:
            m.drape("gravel", q, 0.16, step, r.choice(GRAVEL_TINTS))
    tail = g.intersection(box(x0 + 9.0 * max(1, int((x1 - x0) // 9)), y0 - 1, x1 + 1, y1 + 1))
    if not tail.is_empty:
        m.drape("gravel", tail, 0.16, step, r.choice(GRAVEL_TINTS))


def _clothes(m, x, y, ang, L, r):
    ca, sa = math.cos(ang), math.sin(ang)
    z = float(ground(x, y))
    a = (x - ca * L / 2, y - sa * L / 2, z + 2.25)
    b = (x + ca * L / 2, y + sa * L / 2, z + 2.25)
    for p in (a, b):
        m.tube("metal", [[p[0], p[1], z - 0.05], [p[0], p[1], z + 2.3]], 0.04, 6, color=WIRE)
    pts = [[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] - 0.18 * math.sin(math.pi * t)]
           for t in np.linspace(0, 1, 7)]
    m.tube("metal_dark", pts, 0.012, sides=4, color="#4a4a48", caps=False)
    for _ in range(r.randint(3, 5)):
        j = r.randint(0, 5)
        px, py, pz = pts[j]
        wd, hh = r.uniform(0.6, 1.0), r.uniform(0.8, 1.25)
        du = np.array([-sa, ca]) * wd / 2
        sway = r.uniform(-0.1, 0.1)
        m.quad("fabric", (px + du[0], py + du[1], pz - 0.03), (px - du[0], py - du[1], pz - 0.03),
               (px - du[0] + sway, py - du[1] + sway, pz - hh), (px + du[0] + sway, py + du[1] + sway, pz - hh),
               color=r.choice(CLOTH))


def _garden(m, x, y, ang, r):
    """Fenced 5.5 x 3.6 m vegetable plot with two rows and a hedge strip."""
    ca, sa = math.cos(ang), math.sin(ang)
    z = float(ground(x, y))
    L, W = 5.5, 3.6
    pts = [(x + ca * u - sa * v, y + sa * u + ca * v)
           for u, v in ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]
    m.polygon("soil", pts, z + SOIL_Z, color=SOILC)
    for i in range(4):                                   # low wire fence on posts
        (u0, v0), (u1, v1) = pts[i], pts[(i + 1) % 4]
        n = max(2, int(math.dist((u0, v0), (u1, v1)) / 2.2))
        for k in range(n + 1):
            t = k / n
            m.box("wood", (u0 + (u1 - u0) * t, v0 + (v1 - v0) * t, z + 0.5), (0.07, 0.07, 1.0), color=WOOD)
        for hh in (0.55, 0.95):
            m.tube("metal", [(u0, v0, z + hh), (u1, v1, z + hh)], 0.01, 4, WIRE, caps=False)
    for row in (-0.9, 0.9):                              # two planting rows
        u0, v0 = -L / 2 + 0.4, row
        u1, v1 = L / 2 - 0.4, row
        a = (x + ca * u0 - sa * v0, y + sa * u0 + ca * v0)
        c = (x + ca * u1 - sa * v1, y + sa * u1 + ca * v1)
        m.box("hedge", ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, z + 0.22), (math.dist(a, c), 0.5, 0.32),
              rot=math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])), color=HEDGE if r.random() < 0.5 else ROW)


def _village_plot(m, b, r, lod):
    """One house in the Мамарчев pocket: garden + clothes line on its free (back) side,
    a worn gravel path from the plot to the house wall."""
    ring = b["ring"]
    blds = [Polygon(bb["ring"]).buffer(0.5) for bb in D.in_cell("buildings", "c32_21")]
    e = max((e for e in b["edges"] if e["party"] < 0.5), key=lambda e: e["len"], default=None)
    if e is None or e["len"] < 8:
        return
    a, q = np.array(ring[e["i"]]), np.array(ring[(e["i"] + 1) % len(ring)])
    L = float(np.hypot(*(q - a)))
    d = (q - a) / L
    nrm = np.array(e["normal"], float)
    ang = math.degrees(math.atan2(d[1], d[0]))
    mid = (a + q) / 2

    def clear(x, y, half_l, half_w):
        """Garden footprint fully off the buildings, the lanes and the cell edge."""
        ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        for u, v in ((-half_l, -half_w), (half_l, -half_w), (half_l, half_w), (-half_l, half_w), (0, 0)):
            px, py = x + ca * u - sa * v, y + sa * u + ca * v
            if not _inb(px, py, 1.2) or R.in_lane(px, py, 1.2):
                return False
            if any(poly.covers(Point(px, py)) for poly in blds):
                return False
        return _cls(x, y) in ("grass", "yard", "bare", None)

    for side in (nrm, -nrm):                       # try both faces of the edge
        px, py = float(mid[0] + side[0] * 6.0), float(mid[1] + side[1] * 6.0)
        if not clear(px, py, 3.0, 2.0):
            continue
        _garden(m, px, py, math.radians(ang) + r.uniform(-0.12, 0.12), rng((b["id"], "garden")))
        cx, cy = float(mid[0] + side[0] * 6.0 - d[0] * 6.5), float(mid[1] + side[1] * 6.0 - d[1] * 6.5)
        if clear(cx, cy, 1.2, 1.2):
            _clothes(m, cx, cy, math.radians(ang), 5.0, rng((b["id"], "cloth")))
        g = LineString([(px, py), tuple(mid + side * 0.3)]).buffer(0.55, cap_style=2)
        g = g.intersection(CELL).difference(Polygon(ring))
        if not g.is_empty:
            m.drape("gravel", g, GRAVEL_Z, 4.0, r.choice(GRAVEL_TINTS))
        return


def build(cell, m, lod):
    if lod >= 2:
        return
    byid = D.by_id

    # ---- the two big workshops: shutters, aprons, murals
    b = byid.get("w182314942")
    if b is not None:
        r = rng((b["id"], "doors"))
        for u, wd, h in ((19.0, 3.4, 3.2), (26.0, 3.4, 3.2), (33.2, 2.4, 2.6)):
            _door(m, b, 0, u, wd, h, r.choice(SLATE), r, lod)
        _apron(m, b, 0, 16.0, 38.5, rng((b["id"], "apron")), lod, wide=1.6)
        _mural(m, b, 0, 36.0, 39.0, MURAL[0], rng((b["id"], "m0")), lod)     # artwork e0@35.28
        _mural(m, b, 1, 5.0, 8.5, MURAL[1], rng((b["id"], "m1")), lod)       # "nineties" e1@6.52

    b = byid.get("w182314935")
    if b is not None:
        r = rng((b["id"], "doors"))
        for u in (10.0, 25.0, 40.0):
            _door(m, b, 6, u, 3.6, 3.4, r.choice(SLATE), r, lod)
        _apron(m, b, 6, 7.0, 46.0, rng((b["id"], "apron")), lod, wide=1.8)

    # ---- worn gravel across the yard between the two workshop courts
    g = LineString([(4726, 2646), (4718, 2637), (4710, 2630)]).buffer(1.1, cap_style=2).intersection(CELL)
    if not g.is_empty:
        m.drape("gravel", g, GRAVEL_Z, 4.0 if lod == 0 else 8.0, rng(cell, "yard").choice(GRAVEL_TINTS))

    # ---- the village pocket on Кап. Георги Мамарчев
    for bid in ("w393502601", "w393502572", "w393502575"):
        b = byid.get(bid)
        if b is not None and b.get("cell") == cell:
            _village_plot(m, b, rng((bid, "plot")), lod)


def place(cell):
    """Waste containers behind the workshops, bins by the two restaurant doors."""
    out = []
    r = rng(cell, "place")
    blds = [Polygon(b["ring"]) for b in D.in_cell("buildings", cell)]
    pav = shapely.union_all([SF[k] for k in ("pavement", "path_paved") if SF.get(k) is not None] or
                            [shapely.Point(1e9, 1e9)])

    def ok(x, y, margin=0.5):
        if not _inb(x, y, 1.2):
            return False
        if R.in_lane(x, y, 0.5):
            return False
        return not any(b.buffer(margin).covers(Point(x, y)) for b in blds)

    def zof(x, y):
        return float(ground(x, y)) + (0.13 if pav.covers(Point(x, y)) else 0.0)

    # containers: south of the woodwork shop and west of the transport depot
    for x, y, a in ((4691.0, 2623.0, 105.0), (4697.5, 2622.0, 105.0), (4735.5, 2652.0, 35.0)):
        if ok(x, y, 0.9):
            out.append(("furniture/container_green" if r.random() < 0.6 else "furniture/container",
                        x, y, float(ground(x, y)), a, 1.0))
    # bins by the restaurant doors on Petleshkov
    for x, y in ((4677.6, 2700.6), (4705.0, 2784.8)):
        if ok(x, y):
            out.append(("furniture/bin_steel", x, y, zof(x, y), r.uniform(0, 360), 1.0))
    # a bench pair at the bus stop end of the cobblestones
    if ok(4689.0, 2694.0):
        out.append(("furniture/bench_iron", 4689.0, 2694.0, zof(4689.0, 2694.0), 250.0, 1.0))
    return out