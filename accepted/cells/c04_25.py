"""Courtyards of the small-house neighbourhood (бл. 18А-52, garages, 1950s):
worn dirt paths from every front door across the garden to the pavement, clothes
lines in the gaps between houses and the garage rows, low wire fences with
concrete posts round a few front gardens, a bench and a bin by the little
playground. Heights come from ground(); nothing stands in a traffic lane."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon
from ks import D, ground, rng, surfaces
from ks import roads as RO

HARD = ("pavement", "path_paved", "carriageway", "cycleway", "parking", "building", "tram_bed", "water")
DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "grass": .06, "yard": .06, "wood": .06,
      "playground": .06, "flowerbed": .06, "parking": .0, "industrial": .05, "bare": .05}
SOIL_TINTS = ("#a6bccc", "#9db4c6", "#b0c2ce")          # cool tints: dusty grey earth, not orange
WIRE = "#7c7f7d"


def _hard(sf):
    gs = [sf[k] for k in HARD if k in sf]
    return shapely.union_all(gs) if gs else Point(1e9, 1e9)


def _z(sf, x, y):
    for k, g in sf.items():
        if shapely.contains(g, Point(x, y)):
            return ground(x, y) + DZ.get(k, .06)
    return ground(x, y) + .06


def _drivable(cell):
    out = []
    for r in D.in_cell("roads", cell) or []:
        if r["kind"] in ("primary", "secondary", "tertiary", "residential", "service",
                         "unclassified", "living_street") and len(r["pts"]) > 1:
            out.append((LineString(r["pts"]), r.get("width") or 6.0))
    return out


def _wire_fence(m, a, b, gate=.7, z_base=None):
    """Low wire fence with small concrete posts: a to b, optional gate gap in the middle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = float(np.hypot(*(b - a)))
    if L < 1.2: return
    d = (b - a) / L
    n = max(2, round(L / 2.4))
    ts = [L * i / n for i in range(n + 1)]
    hs = (.45, .75, 1.02)
    for t in ts:
        if gate and abs(t - L / 2) < gate / 2 + .3: continue
        x, y = a + d * t
        z = ground(x, y)
        m.box("concrete", (x, y, z + .5), (.09, .09, 1.0), math.degrees(math.atan2(d[1], d[0])), "#b0aca2")
    for h in hs:
        prev = None
        for t in ts:
            if gate and abs(t - L / 2) < gate / 2: prev = None; continue
            x, y = a + d * t
            p = (x, y, ground(x, y) + h)
            if prev: m.tube("metal", [prev, p], .011, 4, WIRE)
            prev = p


def _clothesline(m, x, y, ang, r):
    """Three posts, one wire, a few pieces of laundry: the gap between house and garages."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    L = r.uniform(6.0, 9.0)
    top = []
    for t in (-L / 2, 0.0, L / 2):
        px, py = x + ca * t, y + sa * t
        z = ground(px, py)
        m.tube("metal_dark", [(px, py, z), (px, py, z + 2.05)], .035, 5, "#6a6d66")
        top.append((px, py, z + 2.0))
    m.tube("metal", [(top[0][0], top[0][1], top[0][2]), (top[2][0], top[2][1], top[2][2])], .01, 4, "#90938f")
    for k in range(r.randint(2, 4)):
        t = r.uniform(-L / 2 + .8, L / 2 - 1.6)
        px, py = x + ca * t, y + sa * t
        zt = ground(px, py) + 1.95
        wd, ln = r.uniform(.55, .8), r.uniform(.9, 1.3)
        col = r.choice(("#b9c0c4", "#c4b8a8", "#8f9ba6", "#c9c2b4", "#a8b0a4"))
        m.quad("fabric", (px - sa * wd / 2, py + ca * wd / 2, zt), (px + sa * wd / 2, py - ca * wd / 2, zt),
               (px + sa * wd / 2, py - ca * wd / 2, zt - ln), (px - sa * wd / 2, py + ca * wd / 2, zt - ln), col)


def build(cell, m, lod):
    if lod > 0: return                                  # far away: the yards read fine without them
    sf = surfaces(cell); hard = _hard(sf); roads = _drivable(cell)
    blds = D.in_cell("buildings", cell) or []
    bx0, by0, bx1, by1 = D.cells[cell]["bounds"]
    houses = [b for b in blds if (b["kind"] in ("apartments", "retail") and (b["levels"] or 0) >= 2)
              or b["id"] == "m1901023401"]
    # ---- worn paths: door -> pavement
    for b in houses:
        r = rng(b["id"], "worn")
        e = b.main_edge()
        R = b["ring"]; p = np.asarray(R[e["i"]], float); q = np.asarray(R[(e["i"] + 1) % len(R)], float)
        mid = (p + q) / 2; n = np.asarray(e["normal"], float)
        start = mid + n * (1.0 + r.uniform(0, .5))
        if not roads: continue
        line = min(roads, key=lambda t: t[0].distance(Point(start)))[0]
        c = line.interpolate(line.project(Point(start)))
        d = np.array([c.x - start[0], c.y - start[1]]); dl = float(np.hypot(*d)) or 1.0; d = d / dl
        # a worn path is never straight: one bend in the middle, narrower at the door
        bend = r.uniform(-1.6, 1.6)
        midp = start + d * (dl * .55) + np.array([-d[1], d[0]]) * bend
        strip = LineString([tuple(start), tuple(midp), tuple(start + d * (dl + 1.0))]).buffer(.42 + r.uniform(-.06, .16), cap_style=1)
        strip = strip.intersection(shapely.box(bx0, by0, bx1, by1)).difference(hard)
        if not strip.is_empty and strip.area > .8:
            m.drape("soil", strip, .075, 2, r.choice(SOIL_TINTS))
    # ---- clothes lines in the gaps house <-> garage row
    garages = [b for b in blds if b["kind"] == "garages"]
    for g in garages:
        r = rng(g["id"], "line")
        if r.random() < .45: continue
        gc = np.asarray(g["centre"], float)
        near = min((b for b in houses if b is not g), key=lambda b: np.hypot(b["centre"][0] - gc[0], b["centre"][1] - gc[1]), default=None)
        if near is None: continue
        dist = math.hypot(near["centre"][0] - gc[0], near["centre"][1] - gc[1])
        if not 10 < dist < 30: continue
        # stand the line on the garage's edge facing the house, 2.5 m clear of the wall
        Gr = [np.asarray(pt, float) for pt in g["ring"]]
        i0 = int(np.argmin([math.hypot(pt[0] - near["centre"][0], pt[1] - near["centre"][1]) for pt in Gr]))
        p0 = Gr[i0]
        u = np.asarray(near["centre"], float) - p0; u = u / (np.hypot(*u) or 1)
        mid = p0 + u * 2.5
        ang = math.degrees(math.atan2(u[1], u[0])) + 90     # line across the gap
        ok = True
        for t in np.linspace(-4.5, 4.5, 10):
            px, py = mid[0] - math.sin(math.radians(ang)) * -t, mid[1] + math.cos(math.radians(ang)) * t
            if any(shapely.contains(Polygon(bb["ring"]), Point(px, py)) for bb in blds): ok = False; break
            if not (bx0 + 1 < px < bx1 - 1 and by0 + 1 < py < by1 - 1): ok = False; break
        if not ok: continue
        _clothesline(m, mid[0], mid[1], ang, r)
    # ---- low wire fences round a few front gardens (gate gap where the path goes)
    for b in houses:
        r = rng(b["id"], "fence")
        if r.random() > .3: continue
        e = b.main_edge()
        R = b["ring"]; p = np.asarray(R[e["i"]], float); q = np.asarray(R[(e["i"] + 1) % len(R)], float)
        mid = (p + q) / 2; n = np.asarray(e["normal"], float); d = (q - p) / (np.hypot(*(q - p)) or 1)
        pav = sf.get("pavement")
        if pav is None: continue
        bp = pav.exterior if pav.geom_type == "Polygon" else max(pav.geoms, key=lambda g: g.length).exterior
        fpt = np.array(bp.interpolate(bp.project(Point(mid))).coords[0])
        if math.hypot(*(fpt - mid)) > 6: continue                    # pavement not in front of this door
        half = min(7.0, e["len"] * .6)
        a, bb = fpt - d * half, fpt + d * half
        ok = True
        for t in np.linspace(-half, half, 12):
            px, py = a + d * (t + half)
            if not (bx0 + 1 < px < bx1 - 1 and by0 + 1 < py < by1 - 1): ok = False; break
            if any(shapely.contains(Polygon(o["ring"]), Point(px, py)) for o in blds if o is not b): ok = False; break
            if RO.in_lane(px, py, .2): ok = False; break
        if not ok: continue
        _wire_fence(m, a, bb, gate=1.5)


def place(cell):
    sf = surfaces(cell)
    # ---- bench and bin at the little playground
    for a in D.in_cell("areas", cell) or []:
        if a["kind"] == "leisure=playground":
            poly = Polygon(a["ring"]); c = poly.representative_point()
            for k, (dx, dy) in enumerate(((3.5, 2.5), (-3.0, -3.0))):
                x, y = c.x + dx, c.y + dy
                if shapely.contains(hard_poly(sf), Point(x, y)): continue
                yield "furniture/bench", x, y, _z(sf, x, y), math.degrees(math.atan2(c.y - y, c.x - x)), 1.0
            yield "furniture/bin_steel", c.x + 1.2, c.y - 3.4, _z(sf, c.x + 1.2, c.y - 3.4), 20.0, 1.0
    # ---- a bin where the garage rows meet the houses (people walk through here)
    blds = D.in_cell("buildings", cell) or []
    g = next((b for b in blds if b["kind"] == "garages" and b["id"] == "w539101791"), None)
    if g:
        x, y = g["centre"][0] + 3.5, g["centre"][1] + 2.5
        yield "furniture/bin_steel", x, y, _z(sf, x, y), 65.0, 1.0


def hard_poly(sf):
    gs = [sf[k] for k in HARD if k in sf]
    return shapely.union_all(gs) if gs else Point(1e9, 1e9)