"""c-6_14: the Бс-69 rows of ж.к. Овча купел 1 (бл. 418-422), the Монтевидео 89 mall,
the restaurant and the garage on бул. Президент Линкълн, and the pitch by Петя Дубарова.

The map data leaves the courtyards as plain grass: what is missing here is what people
actually put there - worn gravel at the stair doors, dry worn grass where the courts are
used, benches under the courtyard trees, a bin by each staircase, a transformer hut at
the court edge, planters at the mall. All heights come from ground(x, y); nothing stands
in a lane and nothing leaves the cell box.
"""
import math
import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces, cell_box, Wall
from ks import roads as R

CELL = "c-6_14"
ROWS = ["w167325901", "w167325902", "w167325909", "w167325910", "w167325911"]   # бл. 418-422
MALL = "w167324417"
EAT = "w1448048719"

_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "playground": .06,
       "pitch": .06, "flowerbed": .06}
_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water")
_PAVE = ("pavement", "path_paved", "cycleway")
GRAVEL = "#cfc9bc"          # worn gravel under the stair doors: grey, dusted
# worn-grass tints: grass_dry.webp is already straw-coloured, so the tint only shifts
# the hue slightly (a dark tint multiplied over it turns to mud); near-white, muted shifts
DRY = "#eef2ec"
DRY_HALO = "#e4e0d2"
STRAW = "#f4ecde"
WORN = "#e8e0cc"
FLOWER = ["#a63d32", "#b0562e", "#c9a13b", "#d8d3c8", "#8a4a6a"]


class _Site:
    """surface lookup + free-spot probe for one cell"""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.cb = cell_box(cell)

    def cls(self, x, y):
        pt = Point(x, y)
        for k in _BLOCK:
            g = self.sf.get(k)
            if g is not None and shapely.covers(g, pt): return k
        for k, g in self.sf.items():
            if k not in _BLOCK and g is not None and shapely.covers(g, pt): return k
        return None

    def z(self, x, y, c=None):
        return float(ground(x, y)) + _DZ.get(c if c is not None else self.cls(x, y), 0.0)

    def in_cell(self, x, y):
        return self.cb.contains(Point(x, y))

    def free(self, x, y, on=(_PAVE + ("grass", "yard"))):
        """standing spot: inside the cell, on a listed surface, out of the traffic lane"""
        return self.in_cell(x, y) and self.cls(x, y) in on and not R.in_lane(x, y, .3)


def _ent_point(b, e, out=0.0):
    """world point of an entrance: e["edge"], e["at"] along it, pushed `out` m outwards"""
    ring = b.ring
    i = e["edge"]
    p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % len(ring)], float)
    u = (p1 - p0); u /= (np.hypot(*u) or 1)
    n = np.array(b.edges[i]["normal"], float)
    q = p0 + u * float(e.get("at") or 0.0) + n * out
    return q, u, n


def _blob(c, u, n, a, b_, r, wob=.25, k=10):
    """worn ellipse around c, long axis along u"""
    pts = []
    a0 = r.uniform(0, 2 * math.pi)
    for i in range(k):
        t = a0 + 2 * math.pi * i / k
        f = 1 + r.uniform(-wob, wob)
        pts.append((c[0] + a * f * math.cos(t) * u[0] + b_ * f * math.sin(t) * n[0],
                    c[1] + a * f * math.cos(t) * u[1] + b_ * f * math.sin(t) * n[1]))
    return Polygon(pts)


def _circle(c, rad, r, wob=.3, k=10):
    return _blob(c, (1, 0), (0, 1), rad, rad, r, wob, k)


def _box(m, mat, cx, cy, z0, w, d, h, rot, color):
    """solid box w x d x h standing on z0, rot in degrees (prop frame: +x along w)"""
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    ux, uy = ca, sa; nx, ny = -sa, ca
    def P(su, sn): return (cx + ux * su + nx * sn, cy + uy * su + ny * sn)
    c = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        m.wall(mat, Wall(p, q, z0, z0 + h), color=color)
    m.polygon(mat, [q for q in c], z0 + h, color=color)
    return c


def build(cell, m, lod):
    if lod > 0: return
    sf = surfaces(cell)
    box = sbox(*cell_box(cell).bounds)
    r = rng(cell, "wear")
    # what worn paths must avoid: asphalt and buildings
    keep = box.difference(shapely.unary_union([g for k in ("carriageway", "building", "tram_bed", "water")
                                               for g in [sf.get(k)] if g is not None and not g.is_empty]))
    # ---- worn gravel at every stair door of the five panel blocks
    for bid in ROWS:
        b = D.by_id[bid]
        for e in (b.entrances or []):
            q, u, n = _ent_point(b, e, 2.0)
            poly = _blob(q, u, n, r.uniform(2.0, 3.0), r.uniform(1.1, 1.7), r) & keep
            if poly.is_empty or poly.area < 1.5: continue
            for g in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
                if g.geom_type == "Polygon" and g.area > 1.0:
                    m.drape("gravel", g, .02, 1.2, GRAVEL)
    # ---- desire lines: worn gravel from each stair door to the kerb, 3 cm above the
    #      door blobs so the two surfaces never share a plane
    road = sf.get("carriageway")
    if road is not None:
        for bid in ROWS:
            b = D.by_id[bid]
            for e in (b.entrances or []):
                q, u, n = _ent_point(b, e, 2.0)
                rp = nearest_points(Point(q), road)[1]
                L = math.hypot(rp.x - q[0], rp.y - q[1])
                if not (6 < L < 60): continue
                poly = shapely.LineString([q, (rp.x, rp.y)]).buffer(r.uniform(.5, .75), 6) & keep
                if poly.is_empty or poly.area < 4: continue
                for g in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
                    if g.geom_type == "Polygon" and g.area > 3:
                        m.drape("gravel", g, .05, 1.2, GRAVEL)
    # ---- worn strip from each playground towards the nearest paving
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        pt = Point(p["x"], p["y"]); best = None
        for k in _PAVE:
            g = sf.get(k)
            if g is None: continue
            q = nearest_points(pt, g)[1]
            d = (q.x - p["x"]) ** 2 + (q.y - p["y"]) ** 2
            if best is None or d < best[0]: best = (d, q)
        if best and 3 < math.sqrt(best[0]) < 40:
            q = best[1]; dx, dy = q.x - pt.x, q.y - pt.y; L = math.hypot(dx, dy)
            u = (dx / L, dy / L); n = (-u[1], u[0])
            poly = _blob((pt.x + dx * .35, pt.y + dy * .35), u, n, L * .38, .8, rng(cell, "strip")) & keep
            if not poly.is_empty and poly.area > 2:
                for g in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
                    if g.geom_type == "Polygon" and g.area > 1.5:
                        m.drape("gravel", g, .02, 1.2, GRAVEL)
    # ---- dry, worn grass over the courts: the lawn people walk on stops being a green carpet.
    # Patches are driven by the lawn polygons themselves (a blind scatter missed the big yards).
    rr = rng(cell, "dry")
    made = 0
    lawns = []
    for k in ("yard", "grass"):
        g = sf.get(k)
        if g is None: continue
        for p in (g.geoms if g.geom_type.startswith("Multi") else [g]):
            if p.area > 100: lawns.append(p)
    lawns.sort(key=lambda p: -p.area)
    for p in lawns:
        n = max(1, min(5, int(p.area // 260)))
        x0, y0, x1, y1 = p.bounds
        for j in range(n):
            q = None
            for _ in range(24):                       # spread points over the whole lawn
                cx = rr.uniform(x0, x1); cy = rr.uniform(y0, y1)
                if shapely.covers(p, Point(cx, cy)): q = (cx, cy); break
            if q is None: continue
            rad = rr.uniform(5.5, 11)
            poly = _circle(q, rad, rr, .35, 9) & keep
            if poly.is_empty or poly.area < 20: continue
            tint = (DRY, STRAW, DRY_HALO, WORN)[(made + j) % 4]
            for g in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
                if g.geom_type == "Polygon" and g.area > 12:
                    m.drape("grass_dry", g, .5, 6, tint)   # TEMP occlusion test
            made += 1
    # ---- bare soil pads where the waste containers stand
    for p in list(D.points.get("waste_disposal", [])) + list(D.points.get("recycling", [])):
        if p.get("cell") != cell: continue
        poly = _circle((p["x"], p["y"] + 1.5), rr.uniform(2.2, 3.2), rr, .3, 9) & keep
        if not poly.is_empty and poly.area > 3:
            for g in (poly.geoms if poly.geom_type.startswith("Multi") else [poly]):
                if g.geom_type == "Polygon" and g.area > 2:
                    m.drape("soil", g, .10, 1.5, "#b9b2a6")
    _hut(m)
    _planters(m)


def _hut(m):
    """transformer hut (ТП) at the edge of the court between бл. 420 and 421"""
    cx, cy = -2862.0, 1300.0
    z = float(ground(cx, cy))
    rot = 100.0                       # door faces the service road
    _box(m, "concrete", cx, cy, z - .05, 2.7, 2.0, .18, rot, "#9d988e")                 # plinth
    _box(m, "concrete_panel", cx, cy, z + .12, 2.4, 1.7, 2.15, rot, "#a9a49a")          # body
    _box(m, "concrete", cx, cy, z + 2.27, 2.6, 1.9, .1, rot, "#8f8b83")                 # roof slab
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    ux, uy = ca, sa; nx, ny = -sa, ca
    # door seam + two vent louvres on the front, 2 cm out of the wall
    for (u0, u1, v0, v1, col) in [(-.35, .35, .1, 1.9, "#6e6a62"),
                                  (-1.0, -.5, 1.55, 1.95, "#57544e"), (.5, 1.0, 1.55, 1.95, "#57544e")]:
        pts = [(cx + ux * u0 + nx * .87, cy + uy * u0 + ny * .87, z + v0),
               (cx + ux * u1 + nx * .87, cy + uy * u1 + ny * .87, z + v0),
               (cx + ux * u1 + nx * .87, cy + uy * u1 + ny * .87, z + v1),
               (cx + ux * u0 + nx * .87, cy + uy * u0 + ny * .87, z + v1)]
        m.quad("metal_dark", *pts, col)


def _planters(m):
    """concrete planters with flowers at the two ends of the mall's street front"""
    b = D.by_id[MALL]
    ring = b.ring
    i = 1                                     # the south wall on the service road
    p0 = np.array(ring[i], float); p1 = np.array(ring[(i + 1) % len(ring)], float)
    L = float(np.hypot(*(p1 - p0)))
    n = np.array(b.edges[i]["normal"], float)
    r = rng(CELL, "planter")
    for at in (4.0, L - 4.0):
        q = p0 + (p1 - p0) * (at / L) + n * 2.0
        z = float(ground(q[0], q[1]))
        rot = math.degrees(math.atan2(n[1], n[0])) + 90
        _box(m, "concrete", q[0], q[1], z, 2.6, .8, .6, rot, "#b3aca1")
        _box(m, "soil", q[0], q[1], z + .55, 2.4, .6, .06, rot, "#6f5b46")
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        for _ in range(22):                   # flowers: small upright cards
            fu = r.uniform(-1.1, 1.1); fn = r.uniform(-.25, .25); fh = r.uniform(.18, .42)
            x = q[0] + ca * fu - sa * fn; y = q[1] + sa * fu + ca * fn
            col = r.choice(FLOWER)
            m.quad("hedge", (x - .14, y, z + .6), (x + .14, y, z + .6), (x + .14, y, z + .6 + fh), (x - .14, y, z + .6 + fh), col,
                   uv=((0, 0), (1, 0), (1, 1), (0, 1)))


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")
    # ---- benches under the courtyard trees, turned towards the trunk
    for t in D.points.get("tree", []):
        if t.get("cell") != cell: continue
        x, y = t["x"], t["y"]
        if not S.in_cell(x, y) or S.cls(x, y) in _BLOCK: continue
        if r.random() > .5: continue
        best = None
        for k in range(8):                                  # prefer the paving beside the tree
            a = math.pi * k / 4 + r.uniform(-.25, .25)
            for d in (2.0, 2.6, 3.2):
                bx, by = x + math.cos(a) * d, y + math.sin(a) * d
                if S.free(bx, by, _PAVE): best = (bx, by); break
            if best: break
        if best is None:                                    # else on the grass, close to the trunk
            for k in range(8):
                a = math.pi * k / 4 + r.uniform(-.25, .25)
                bx, by = x + math.cos(a) * 1.7, y + math.sin(a) * 1.7
                if S.free(bx, by, ("grass", "yard")): best = (bx, by); break
            if best is None: continue
        bx, by = best
        rot = math.degrees(math.atan2(y - by, x - bx))
        name = "bench_iron" if r.random() < .5 else "bench"
        yield "furniture/" + name, bx, by, S.z(bx, by), rot, .92 + .16 * r.random()
    # ---- a bin beside most stair doors
    for bid in ROWS:
        b = D.by_id[bid]
        for e in (b.entrances or []):
            if r.random() > .45: continue
            q, u, n = _ent_point(b, e, 1.1)
            if not S.free(q[0], q[1]): continue
            yield "furniture/bin_steel", q[0], q[1], S.z(*q), r.uniform(0, 360), 1.0
    # ---- one bench watching each playground
    for p in D.points.get("playground", []):
        if p.get("cell") != cell: continue
        for k in range(8):
            a = math.pi * k / 4
            bx, by = p["x"] + math.cos(a) * 3.0, p["y"] + math.sin(a) * 3.0
            if S.free(bx, by):
                yield "furniture/bench_iron", bx, by, S.z(bx, by), math.degrees(a) + 180, 1.0
                break
    # ---- bike racks at the blind gable ends of the panel rows: the blank wall
    #      gets something to look at at street level
    for bid in ROWS:
        b = D.by_id[bid]
        ring = b.ring
        ne = len(ring)
        lens = [float(np.hypot(*(np.array(ring[(i + 1) % ne]) - np.array(ring[i])))) for i in range(ne)]
        li = int(np.argmax(lens))
        axis = (np.array(ring[(li + 1) % ne]) - np.array(ring[li])) / lens[li]
        ctr = np.array(ring, float).mean(0)
        for i in range(ne):
            L = lens[i]
            d = (np.array(ring[(i + 1) % ne]) - np.array(ring[i])) / L
            nrm = np.array([d[1], -d[0]])
            if not (abs(nrm @ axis) > .7 and L < 17 and L < .35 * lens[li]): continue
            if nrm @ ((np.array(ring[i]) + np.array(ring[(i + 1) % ne])) / 2 - ctr) < 0: nrm = -nrm
            if r.random() > .6: continue
            q = (np.array(ring[i]) + np.array(ring[(i + 1) % ne])) / 2 + nrm * 1.3
            if not S.free(q[0], q[1], _PAVE + ("grass", "yard")): continue
            rot = math.degrees(math.atan2(d[1], d[0])) - 90
            yield "furniture/bike_rack", q[0], q[1], S.z(*q), rot, 1.0
    # ---- a table or two by the restaurant, on the cell side of its wall
    b = D.by_id[EAT]
    ring = b.ring
    for ei in (1, 7, 5):                          # walls that stay inside the cell box
        p0 = np.array(ring[ei], float); p1 = np.array(ring[(ei + 1) % len(ring)], float)
        n = np.array(b.edges[ei]["normal"], float)
        for at in (0.3, 0.5, 0.7):
            q = p0 + (p1 - p0) * at + n * 1.6
            if S.free(q[0], q[1], _PAVE + ("grass", "yard")):
                rot = math.degrees(math.atan2(n[1], n[0]))
                yield "furniture/picnic_table", q[0], q[1], S.z(*q), rot + r.uniform(-8, 8), 1.0
                break