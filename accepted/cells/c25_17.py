"""c25_17 - Rakovski / Tsar Osvoboditel / Aksakov block + the Japanese garden (east corner).
Stands alone (no imports from other cell files). lod 0 only: gravel rim path and flowerbeds
in the garden, worn dirt paths across the block courtyards, cafe terraces on the pavement
where the map names a cafe/restaurant/bar. All heights from ground(x, y)."""
import math
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, LineString
from ks import D, ground, rng, surfaces, cell_box
from ks import roads as R

CAFE = ("amenity=cafe", "amenity=restaurant", "amenity=bar", "amenity=fast_food", "amenity=ice_cream", "amenity=pub")
WOOD = "#8a6a42"
METAL = "#5c6258"
TABLE_TOP = ["#d8d5cc", "#b0562e", "#3c6e46"]            # white plastic, the odd cafe red/green
PARASOL = ["#c9bfa0", "#a8543e", "#77806b"]               # faded canvas


# ---------------------------------------------------------------- helpers
def _cls(S, x, y):
    for k, g in S.items():
        if g is not None and not g.is_empty and g.contains(Point(x, y)):
            return k
    return None


def _rot_rect(cx, cy, ang, hl, hw):
    c, s = math.cos(ang), math.sin(ang)
    pts = []
    for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)):
        pts.append((cx + u * c - v * s, cy + u * s + v * c))
    return Polygon(pts)


def _yard_paths(m, S, bx, r):
    """Worn dirt paths where people actually cut across the block courtyards."""
    y = S.get("yard")
    if y is None or y.is_empty:
        return
    parts = y.geoms if y.geom_type == "MultiPolygon" else [y]
    for p in parts:
        if p.area < 220:
            continue
        p = p.intersection(bx)
        if p.is_empty or p.area < 120:
            continue
        mrr = p.minimum_rotated_rectangle
        co = list(mrr.exterior.coords)[:-1]
        e = [(math.dist(co[i], co[(i + 1) % 4]), co[i], co[(i + 1) % 4]) for i in range(4)]
        L, a, b = max(e)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        c = mrr.centroid
        n_paths = 2 if p.area > 750 else 1
        for k in range(n_paths):
            aa = ang + (math.pi / 2 if k else 0)
            w = r.uniform(.55, .75)
            path = _rot_rect(c.x, c.y, aa, L / 2 - .6, w).intersection(p.buffer(-.25))
            if path.is_empty or path.area < 8:
                continue
            m.drape("soil", path, .085, 2, "#d8d0c0" if r.random() < .5 else "#cfc6b4")


def _cafe_spots(cell, S, bx):
    """Table spots on the pavement outside every mapped cafe/restaurant/bar facade."""
    out, seen = [], set()
    for b in D.in_cell("buildings", cell):
        E = {e["i"]: e for e in b.get("edges") or []}
        for p in b.get("pois") or []:
            if p.get("kind") not in CAFE:
                continue
            ei = p.get("edge")
            e = E.get(ei)
            if e is None:
                continue
            i0 = ei
            r0, r1 = b["ring"][i0], b["ring"][(i0 + 1) % len(b["ring"])]
            dx, dy = r1[0] - r0[0], r1[1] - r0[1]
            L = math.hypot(dx, dy)
            if L < 4:
                continue
            ux, uy = dx / L, dy / L
            nx, ny = e.get("normal") or (uy, -ux)      # outward normal from the map record
            at = min(max(float(p.get("at") or 0), 1.2), L - 1.2)
            wx, wy = r0[0] + ux * at, r0[1] + uy * at
            if _cls(S, wx + nx * .5, wy + ny * .5) in ("building", None):
                nx, ny = -nx, -ny
            key = (round(wx, 0), round(wy, 0))
            if key in seen:
                continue
            for off in (1.9, 2.5, 3.1, 3.7):
                x, y = wx + nx * off, wy + ny * off
                if not bx.buffer(-1.2).contains(Point(x, y)):
                    continue
                if R.in_lane(x, y, .35):
                    continue
                if _cls(S, x, y) in ("pavement", "path_paved", "yard"):
                    seen.add(key)
                    out.append((x, y, math.degrees(math.atan2(-nx, -ny))))
                    break
    return out


def _table(m, x, y, z, ang, r):
    """One bistro table with two chairs; ang = direction the row of chairs points."""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    top = r.choice(TABLE_TOP)
    rr = .36
    ring = [(x + rr * math.cos(t * math.pi / 6), y + rr * math.sin(t * math.pi / 6)) for t in range(12)]
    m.prism("plastic", ring, z + .71, z + .75, color=top)
    m.prism("metal", [(x + .035 * math.cos(t * math.pi / 2), y + .035 * math.sin(t * math.pi / 2)) for t in range(4)], z, z + .71, color=METAL)
    for sgn in (1, -1):
        cx, cy = x + c * sgn * .85, y + s * sgn * .85
        rot = ang + (0 if sgn > 0 else 180)
        m.box("plastic", (cx, cy, z + .44), (.40, .38, .04), rot, color=top if r.random() < .3 else "#8f9294")
        for du, dv in ((-.16, -.14), (.16, -.14), (-.16, .14), (.16, .14)):
            px = cx + du * math.cos(math.radians(rot)) - dv * math.sin(math.radians(rot))
            py = cy + du * math.sin(math.radians(rot)) + dv * math.cos(math.radians(rot))
            m.box("metal", (px, py, z + .21), (.03, .03, .42), 0, METAL)
        bxp, byp = cx + c * sgn * .19, cy + s * sgn * .19           # backrest on the far side
        m.box("plastic", (bxp, byp, z + .68), (.04 * abs(c) + .38 * abs(s), .04 * abs(s) + .38 * abs(c), .42), rot, color="#8f9294")


def _parasol(m, x, y, z, r):
    h, rr = 2.45, 1.35
    m.prism("metal", [(x + .02 * math.cos(t * math.pi / 2), y + .02 * math.sin(t * math.pi / 2)) for t in range(4)], z, z + h, color=METAL)
    col = r.choice(PARASOL)
    n = 10
    ring = [(x + rr * math.cos(i * 2 * math.pi / n), y + rr * math.sin(i * 2 * math.pi / n), z + h - .55) for i in range(n)]
    apex = (x, y, z + h - .05)
    tri = []
    for i in range(n):
        tri.extend([apex, ring[i], ring[(i + 1) % n]])
    m.tri("fabric", tri, color=col)


def _table_ok(x, y, ang):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = [(x, y)]
    for sgn in (1, -1):
        pts.append((x + c * sgn * .85, y + s * sgn * .85))
    pts.append((x + .95 * -s, y + .95 * c))                            # parasol beside the table
    return all(not R.in_lane(px, py, .45) for px, py in pts)


def _terraces(m, cell, S, bx):
    r = rng(cell, "terrace")
    for x, y, ang in _cafe_spots(cell, S, bx):
        if not _table_ok(x, y, ang):
            continue
        z = ground(x, y) + .13
        _table(m, x, y, z, ang + r.uniform(-8, 8), r)
        if r.random() < .45:
            _parasol(m, x + .9 * math.cos(math.radians(ang + 90)), y + .9 * math.sin(math.radians(ang + 90)), z, r)


def _garden(m, cell, r):
    """The Japanese garden's east corner of c25_17: gravel rim path, soil flowerbeds."""
    bx = cell_box(cell)
    for a in D.in_cell("areas", cell):
        if a["kind"] != "leisure=park":
            continue
        g = Polygon(a["ring"], a.get("holes") or []).intersection(bx)
        if g.is_empty or g.area < 300:
            continue
        rim = g.difference(g.buffer(-1.5))
        m.drape("gravel", rim, .08, 2, "#e2ded4")
        # flowerbeds set in from the rim, away from the benches cluster
        c = g.centroid
        vs = list(Polygon(a["ring"]).exterior.coords)[:-1]
        for i, v in enumerate(vs):
            if r.random() < .35:
                continue
            px, py = v[0] * .72 + c.x * .28, v[1] * .72 + c.y * .28
            if not bx.buffer(-4).contains(Point(px, py)):
                continue
            rad = r.uniform(1.8, 3.2)
            bed = Point(px, py).buffer(rad, 12).intersection(g.buffer(-2.2))
            if bed.is_empty or bed.area < 3:
                continue
            m.drape("soil", bed, .14, 2, "#8a7458" if r.random() < .5 else "#7d6a50")


# ---------------------------------------------------------------- entry points
def build(cell, m, lod):
    if lod > 0:
        return
    r = rng(cell, "paths")
    S = surfaces(cell)
    bx = cell_box(cell)
    _yard_paths(m, S, bx, r)
    _terraces(m, cell, S, bx)
    if cell == "c25_17":
        _garden(m, cell, rng(cell, "garden"))


def place(cell):
    return []