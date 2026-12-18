"""Cell c03_31 (Модерно предградие югозапад, west): the EKO fuel station forecourt
gets its pump islands and price pylon under the canopy, concrete aprons in front of
the Slivnitsa / Tomo Davidov shop row, a worn dirt verge along Майски ден where the
cars park, gravel and oil-stain yards around the four industrial sheds, and a few
clothes lines in the house courts.  Nothing tall in the traffic lanes."""
import math
import shapely
from shapely.geometry import LineString, Point
from ks import D, ground, rng, surfaces

PAVE_Z = 0.13        # pavement / path_paved height above terrain
APRON_Z = 0.14       # concrete apron: 1 cm above the pavement, never in a lane
DIRT_Z = 0.09        # dirt / gravel on grass (grass is 0.06)
YARD_Z = 0.08        # gravel on the industrial yard

# --- the canopy (w498112869): its ring, long axis and the two pump islands -------
# long axis from (-1163.96,4747.58) to (-1144.76,4770.14), angle 49.6 deg;
# islands run along it at +-4.5 m across the middle.
CANOPY_AXIS = ((-1163.96, 4747.58), (-1144.76, 4770.14))
ISLAND_ANG = 49.6
ISLANDS = [(-1158.2, 4762.1), (-1165.0, 4767.9)]     # island centres, 7.2 x 1.35 m
ISLAND_L, ISLAND_W, ISLAND_H = 7.2, 1.35, 0.16
PYLON = (-1146.0, 4775.0)                            # price pylon, NE corner of the canopy

# shops that get a concrete forecourt apron on their open side
SHOP_IDS = ("w26650578", "w744824718", "w26668274", "w498112854", "w501073369",
            "w166923370", "w498112811", "w26672355", "w498112861", "w26672156")
SHED_IDS = ("w498112838", "w498112851", "w498112801", "w498112849")

# Майски ден: the dirt verge between the carriageway and the house fronts
CLOTHESLINES = [
    ((-1186.5, 4637.5), (-1189.5, 4635.5)),   # court of бл.23 / Майски ден 25
    ((-1108.0, 4617.0), (-1105.0, 4615.0)),   # between Майски ден 18 and 20A
    ((-1193.0, 4646.0), (-1190.0, 4644.0)),   # court of Майски ден 25
]
FABRIC = ("#c9c2b4", "#aeb6bd", "#c4b8a8", "#9aa7a0", "#b9a8a0", "#d3cec2")
OIL = ("#8f8b83", "#7d7a72", "#a09c92")
DIRT = ("#b0a48e", "#a89c86", "#cfc4ac")


def _ring(cid):
    for b in D.buildings:
        if b["id"] == cid:
            return b["ring"]
    return None


def _island_rect(cx, cy, L, W, ang):
    a = math.radians(ang); C, S = math.cos(a), math.sin(a)
    return [(cx + u * C - v * S, cy + u * S + v * C) for u, v in
            ((-L / 2, -W / 2), (L / 2, -W / 2), (L / 2, W / 2), (-L / 2, W / 2))]


# ---------------------------------------------------------------- pieces
def _ribbon(m, pts, w, mat, tint, dz, step, r, patches, patch_cols):
    """A worn path: the ribbon itself, then a few darker / lighter pours on top."""
    line = LineString(pts)
    g = line.buffer(w / 2, cap_style=1, join_style=1)
    m.drape(mat, g, dz, step, tint)
    if not patches:
        return
    for _ in range(max(2, int(line.length / 14))):
        p = line.interpolate(r.random() * line.length)
        s = r.uniform(0.9, 2.2); a = r.uniform(0, math.pi)
        ca, sa = math.cos(a), math.sin(a)
        q = [(p.x + s * (dx * ca - dy * sa), p.y + s * (dx * sa + dy * ca))
             for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]
        poly = shapely.Polygon(q).intersection(g)
        if poly.is_empty or poly.area < 0.4:
            continue
        m.drape(mat, poly, dz + 0.02, 2, r.choice(patch_cols))


def _clothesline(m, p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1.5:
        return
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    g0, g1 = ground(x0, y0), ground(x1, y1)
    for (x, y, gz) in ((x0, y0, g0), (x1, y1, g1)):
        m.tube("wood", [(x, y, gz - 0.05), (x, y, gz + 1.9)], 0.05, 6, "#8d7d64")
    pts, n = [], 6
    for i in range(n + 1):
        t = i / n
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        pts.append((x, y, g0 + (g1 - g0) * t + 1.86 - 0.24 * math.sin(math.pi * t)))
    m.tube("metal_dark", pts, 0.012, 4, "#71695f")
    for t in sorted(r.uniform(0.28, 0.72) for _ in range(2)):
        i = min(n - 1, max(0, int(t * n)))
        a, b = pts[i], pts[i + 1]
        f = t * n - i
        top0 = tuple(a[k] + (b[k] - a[k]) * f for k in range(3))
        top1 = tuple(top0[k] + (b[k] - a[k]) * 0.55 for k in range(3))
        drop = r.uniform(0.9, 1.15); sway = r.uniform(-0.15, 0.15)
        bot0 = (top0[0] + nx * sway, top0[1] + ny * sway, top0[2] - drop)
        bot1 = (top1[0] + nx * sway, top1[1] + ny * sway, top1[2] - drop + r.uniform(-0.06, 0.06))
        col = r.choice(FABRIC)
        for off in (0.015, -0.015):
            ox, oy = nx * off, ny * off
            m.quad("fabric",
                   (top0[0] + ox, top0[1] + oy, top0[2]),
                   (top1[0] + ox, top1[1] + oy, top1[2]),
                   (bot1[0] + ox, bot1[1] + oy, bot1[2]),
                   (bot0[0] + ox, bot0[1] + oy, bot0[2]), col)


def _fuel_station(m, r, fine):
    """Two low pump islands under the canopy (kept below 20 cm so nothing stands
    where the check looks for people) and the price pylon at the NE corner."""
    for (cx, cy) in ISLANDS:
        rect = _island_rect(cx, cy, ISLAND_L, ISLAND_W, ISLAND_ANG)
        m.sweep("kerb", [(-.09, 0), (.09, 0), (.09, ISLAND_H), (-.09, ISLAND_H)],
                rect, closed=True, z=lambda xs, ys: ground(xs, ys), caps=False, color="#a9a59d")
        inner = shapely.Polygon(rect).buffer(-.14)
        m.drape("concrete", inner, ISLAND_H, 2, "#b3aea2")
        if fine:
            for _ in range(3):                       # drip stains on the island top
                px = cx + r.uniform(-2.6, 2.6); py = cy + r.uniform(-.3, .3)
                s = r.uniform(.25, .5)
                m.drape("concrete", shapely.box(px - s, py - s * .5, px + s, py + s * .5),
                        ISLAND_H + .015, 2, r.choice(OIL))
    # price pylon: two posts, white lower panel, faded red upper panel
    (px, py) = PYLON
    a = math.radians(ISLAND_ANG); ux, uy = math.cos(a), math.sin(a)
    gz = ground(px, py)
    for s in (-1.35, 1.35):
        x, y = px + ux * s, py + uy * s
        m.tube("metal_dark", [(x, y, gz - .05), (x, y, gz + 4.35)], .09, 6, "#6a6e70")
    for (z0, z1, col) in ((2.85, 3.6, "#d8d5cd"), (3.6, 4.35, "#a8443a")):
        ring = _island_rect(px, py, 3.0, .16, ISLAND_ANG)
        m.prism("flat", ring, gz + z0, gz + z1, [], color=col)
    m.prism("metal_dark", _island_rect(px, py, 3.1, .2, ISLAND_ANG), gz + 4.35, gz + 4.45,
            [], color="#5c5f5e")


# ---------------------------------------------------------------- build
def build(cell, m, lod):
    if lod > 1:
        return
    r = rng(cell, "forecourt")
    step = 4 if lod == 0 else 16
    fine = lod == 0
    S = surfaces(cell)
    roads = S.get("carriageway")
    built = S.get("building")
    free = shapely.union_all([S[k] for k in ("yard", "grass", "industrial") if k in S])
    no_free = shapely.union_all([g for g in (roads, built, S.get("pavement")) if g is not None])

    _fuel_station(m, r, fine)

    # concrete aprons in front of the shops, only where open ground allows
    for cid in SHOP_IDS:
        ring = _ring(cid)
        if not ring:
            continue
        poly = shapely.Polygon(ring)
        apron = poly.buffer(2.6, join_style=1).difference(poly).intersection(free).difference(no_free.buffer(.2))
        for p in (apron.geoms if apron.geom_type == "MultiPolygon" else [apron]):
            if p.is_empty or p.area < 6 or p.area > 260:
                continue
            m.drape("concrete", p, APRON_Z, step, "#ada89e")
            if fine:
                for _ in range(max(1, int(p.area / 90))):
                    x0, y0, x1, y1 = p.bounds
                    cx = r.uniform(x0, x1); cy = r.uniform(y0, y1); s = r.uniform(.3, .9)
                    q = shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(p)
                    if not q.is_empty and q.area > .5:
                        m.drape("concrete", q, APRON_Z + .02, 2, r.choice(OIL))

    # worn gravel verge along Майски ден, between the road and the house fronts
    if roads is not None:
        for p in (roads.geoms if roads.geom_type == "MultiPolygon" else [roads]):
            if 400 < p.area < 1100:                       # the Майски ден band
                verge = p.buffer(2.8, join_style=1).difference(p).intersection(free).difference(built)
                if not verge.is_empty:
                    m.drape("gravel", verge, DIRT_Z, step, "#c3b9a3")
                    if fine:
                        line = verge.convex_hull.exterior
                        for _ in range(6):
                            q = line.interpolate(r.random() * line.length)
                            s = r.uniform(.8, 2.0); a = r.uniform(0, math.pi)
                            ca, sa = math.cos(a), math.sin(a)
                            poly = shapely.Polygon([(q.x + s * (dx * ca - dy * sa), q.y + s * (dx * sa + dy * ca))
                                                    for dx, dy in ((-0.5, -0.4), (0.5, -0.5), (0.5, 0.45), (-0.45, 0.5))]).intersection(verge)
                            if not poly.is_empty and poly.area > .6:
                                m.drape("gravel", poly, DIRT_Z + .02, 2, r.choice(DIRT))

    # dusty gravel + oil around the industrial sheds
    if "industrial" in S:
        for cid in SHED_IDS:
            ring = _ring(cid)
            if not ring:
                continue
            poly = shapely.Polygon(ring)
            g = poly.buffer(4.5, join_style=1).intersection(S["industrial"]).difference(poly)
            if g.is_empty or g.area < 10:
                continue
            m.drape("gravel", g, YARD_Z, step, "#bfb6a0")
            if fine:
                for _ in range(max(2, int(g.area / 120))):
                    x0, y0, x1, y1 = g.bounds
                    cx = r.uniform(x0, x1); cy = r.uniform(y0, y1); s = r.uniform(.3, .8)
                    q = shapely.box(cx - s, cy - s * .7, cx + s, cy + s * .7).intersection(g)
                    if not q.is_empty and q.area > .5:
                        m.drape("concrete", q, YARD_Z + .02, 2, r.choice(OIL))

    if fine:
        for p0, p1 in CLOTHESLINES:
            _clothesline(m, p0, p1, r)


# ---------------------------------------------------------------- place
def place(cell):
    r = rng(cell, "place")
    S = surfaces(cell)
    pav = S.get("pavement")
    def z(x, y):
        g = ground(x, y)
        if pav is not None and pav.contains(Point(x, y)):
            g += PAVE_Z
        return g
    for n, x, y, rot in (
        ("furniture/bin_steel", -1159.5, 4780.5, 20),     # by the station shop / kiosk
        ("furniture/bin_steel", -1172.5, 4745.5, 130),    # south end of the forecourt
        ("furniture/bin_steel", -1170.5, 4712.5, 60),     # by the pharmacy entrance
        ("furniture/bench_iron", -1172.0, 4714.0, 205),   # pharmacy, facing Сливница
        ("furniture/bench_iron", -1189.0, 4636.0, 315),   # Майски ден house court
        ("furniture/container", -1143.0, 4694.5, 115),    # fixa.bg scrap corner
        ("furniture/container_green", -1141.5, 4692.5, 115),
        ("furniture/bollard", -1163.0, 4779.0, 30),       # keep cars off the shop front
        ("furniture/bollard", -1158.0, 4778.0, 30),
    ):
        yield n, x, y, z(x, y), rot + r.uniform(-6, 6), 0.95 + 0.1 * r.random()