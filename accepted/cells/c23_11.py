"""c23_11 hand-made details: bank railings on the Evlogi canal; the school yard of the 120. OU
"G. S. Rakovski" gets its flagpole, benches, bins and bike racks; the kindergarten keeps its
playground set and the two pedestrian squares get benches; one billboard by the service road."""
import math
from shapely.geometry import Point, Polygon
from ks import Mesh, D, ground, rng, surfaces
from ks import roads as R

RAIL_OFF = 0.7          # railing line stands this far off the water edge
RAIL_H = 1.05           # railing height above the kerb
POST_STEP = 2.5         # post spacing, m
BENCH_OFF = 3.5         # promenade benches stand this far off the bank


def _cls(sf, x, y):
    pt = Point(x, y)
    for k, g in sf.items():
        if g.contains(pt): return k
    return None


def _banks(cell, sf):
    """[(p, q, n)] the long straight bank edges of the canal, n = outward normal."""
    w = sf.get("water")
    out = []
    if w is None: return out
    for g in getattr(w, "geoms", [w]):
        if g.geom_type != "Polygon": continue
        xy = list(g.exterior.coords)[:-1]
        c = g.centroid
        for i in range(len(xy)):
            p, q = xy[i], xy[(i + 1) % len(xy)]
            L = math.dist(p, q)
            if L < 18: continue
            dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            n = (-dy, dx)
            if (c.x - p[0]) * n[0] + (c.y - p[1]) * n[1] > 0: n = (dy, -dx)
            out.append((p, q, n))
    return out


def _railings(cell, m, lod, sf):
    """Concrete kerb + steel post railing along every bank that is not the carriageway."""
    if lod >= 2: return
    for p, q, n in _banks(cell, sf):
        L = math.dist(p, q)
        a = (p[0] + (q[0] - p[0]) * 1.6 / L, p[1] + (q[1] - p[1]) * 1.6 / L)      # stop clear of the corners
        b = (q[0] - (q[0] - p[0]) * 1.6 / L, q[1] - (q[1] - p[1]) * 1.6 / L)
        off = [(a[0] + (b[0] - a[0]) * t + n[0] * RAIL_OFF,
                a[1] + (b[1] - a[1]) * t + n[1] * RAIL_OFF) for t in (0, .25, .5, .75, 1)]
        if any(_cls(sf, x, y) in ("carriageway", "building", "water", None) for x, y in off): continue
        z0 = ground(sum(x for x, _ in off) / 5, sum(y for _, y in off) / 5)
        m.sweep("concrete", [(-.14, 0), (.14, 0), (.14, .22), (-.14, .22)], off, z0, caps=True, color="#a8a49a")
        m.sweep("metal", [(-.035, RAIL_H), (.035, RAIL_H)], off, z0, caps=False, color="#6f7478")
        m.sweep("metal", [(-.025, RAIL_H * .55), (.025, RAIL_H * .55)], off, z0, caps=False, color="#6f7478")
        if lod: continue
        nn = max(2, int(math.dist(a, b) / POST_STEP))
        for k in range(nn + 1):
            t = k / nn
            x, y = a[0] + (b[0] - a[0]) * t + n[0] * RAIL_OFF, a[1] + (b[1] - a[1]) * t + n[1] * RAIL_OFF
            m.box("metal_dark", (x, y, z0 + RAIL_H / 2 + .11), (.06, .06, RAIL_H), 0, "#565b5f")


def _flagpole(m, x, y, h, lod):
    """Ground flagpole with the Bulgarian tricolour hanging from the top."""
    z = ground(x, y)
    m.box("concrete", (x, y, z + .15), (.5, .5, .3), 0, "#a9a59b")
    m.tube("metal", [(x, y, z), (x, y, z + h)], .06, 8, "#9aa0a4")
    m.revolve("metal", [(0, h + .18), (.09, h + .1), (.09, 0)], (x, y, z + h - .1), 8, "#b9bec2")
    if lod: return
    wdt = 1.6
    for i, col in enumerate(("#e8e6e0", "#2e7d5b", "#b03a2e")):
        zt = z + h - .15 - i * .34
        m.quad("fabric", (x + .07, y, zt), (x + .07, y + wdt, zt), (x + .07, y + wdt, zt - .34), (x + .07, y, zt - .34), col)


def _billboard(m, x, y, rot, lod):
    z = ground(x, y)
    a = math.radians(rot)
    for s in (-1.4, 1.4):
        m.box("metal_dark", (x - math.sin(a) * s, y + math.cos(a) * s, z + 1.3), (.12, .12, 2.6), rot, "#5d6165")
    m.box("metal", (x, y, z + 3.6), (.16, 4.2, 2.3), rot, "#8d9094")
    if not lod:
        m.box("flat", (x + math.cos(a) * .09, y + math.sin(a) * .09, z + 3.6), (.03, 3.9, 2.0), rot, "#c9c4b2")


def build(cell, m, lod):
    sf = surfaces(cell)
    _railings(cell, m, lod, sf)
    _flagpole(m, 2986, 642, 9.0, lod)                                 # school yard, by the main entrance
    _billboard(m, 2809, 735, -90, lod)                                # faces the service road


def place(cell):
    sf = surfaces(cell)
    r = rng(cell, "c23")
    OK = ("grass", "pavement", "path_paved", "yard", "pitch")

    def spot(x, y):
        cls = _cls(sf, x, y)
        if cls not in OK or R.in_lane(x, y, .5): return None
        return x, y, ground(x, y) + (.13 if cls in ("pavement", "path_paved") else .06)

    # ---- promenade benches on the canal banks
    for p, q, n in _banks(cell, sf):
        rot = math.degrees(math.atan2(-n[1], -n[0]))
        for t in (.15, .35, .55, .75, .9):
            s = spot(p[0] + (q[0] - p[0]) * t + n[0] * BENCH_OFF, p[1] + (q[1] - p[1]) * t + n[1] * BENCH_OFF)
            if s: yield "furniture/bench_iron", s[0], s[1], s[2], rot + r.uniform(-6, 6), 1.0

    # ---- school yard: benches face the school, bins and bike racks by the entrance
    for x, y in ((2980, 638), (2992, 645), (2974, 646)):
        s = spot(x, y)
        if s: yield "furniture/bench_iron", s[0], s[1], s[2], math.degrees(math.atan2(662 - y, 2970 - x)), 1.0
    for x, y in ((2988, 641), (2998, 648)):
        s = spot(x, y)
        if s: yield "furniture/bin_steel", s[0], s[1], s[2], 0, 1.0
    s = spot(3002, 652)
    if s: yield "furniture/bike_rack", s[0], s[1], s[2], 25, 1.0

    # ---- the kindergarten playground set on its mapped spot
    px, py = 2840, 602
    for i, (nm, dx, dy) in enumerate((("swing", 0, 0), ("slide", 2.6, 1.2), ("spring_rider", -2.4, 1.6))):
        s = spot(px + dx, py + dy)
        if s: yield "furniture/" + nm, s[0], s[1], s[2], 200 + 40 * i, 0.82

    # ---- benches on the two pedestrian squares by the kindergarten
    for a in D.in_cell("areas", cell):
        if a.get("kind") != "area:highway=pedestrian": continue
        poly = Polygon(a["ring"], a.get("holes") or ())
        c = poly.centroid
        s = spot(c.x, c.y)
        if s: yield "furniture/bench", s[0], s[1], s[2], math.degrees(math.atan2(660 - c.y, 2870 - c.x)), 1.0
        s2 = spot(c.x + 3, c.y + 2)
        if s2: yield "furniture/bin_steel", s2[0], s2[1], s2[2], 0, 1.0