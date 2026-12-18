"""c18_15 - Centre, Krasno Selo North (bul. Gen. Skobelev, Laiosh Kosjut, Buzludzha, Lyulin planina).

What the generic modules leave empty in this cell:
- worn dirt desire-lines from every entrance across the yards to the pavement,
- courtyard trees (none are mapped here) with benches under a few of them,
- a cafe terrace on Laiosh Kosjut 35 (amenity=cafe) and picnic tables in the courts,
- clothes lines in the gardens of the old house quarter (Buzludzha / Lyulin planina),
- bike racks by the shop blocks on the boulevard, a hydrant by the crossings.
lod 0 only; lod 1 draws nothing.
"""
import math
import shapely
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.ops import nearest_points
from ks import D, ground, rng, surfaces
from ks import roads as R

X0, Y0, X1, Y1 = 1800, 1400, 2000, 1600
PATH_DZ = .10                 # worn dirt above the yard patches (.035-.08), under the pavement (.13)
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .10, "grass": .06, "wood": .06, "yard": .08, "bare": .05,
       "flowerbed": .06, "playground": .06, "pitch": .06, "parking": 0.0}
ROADK = ("primary", "primary_link", "secondary", "tertiary", "residential", "service", "unclassified", "living_street")
TREE_MIX = (("ash", .28, 12.5), ("maple", .24, 10.5), ("fruit", .14, 6.0), ("chestnut", .12, 12.0),
            ("lime", .12, 13.0), ("spruce", .10, 9.0))          # name, weight, typical courtyard height
NOM = {"ash": 15.8, "maple": 12.7, "fruit": 5.5, "chestnut": 15.4, "lime": 16.2, "spruce": 18.2}
CLS_KEYS = ("pavement", "path_paved", "cycleway", "path_unpaved", "steps", "grass", "wood",
            "yard", "bare", "flowerbed", "playground", "pitch", "parking")


class _Site:
    """surfaces + building/traffic masks of one cell, buffers cached per margin"""

    def __init__(self, cell):
        self.sf = surfaces(cell)
        self.hs = shapely.union_all([Polygon(b.ring) for b in D.in_cell("buildings", cell)])
        self.lanes = shapely.union_all([R.line(r).buffer(r["width"] / 2 - .1, cap_style=2)
                                        for r in R.drivable() if not r["tunnel"] and not r["bridge"]])
        shapely.prepare(self.hs); shapely.prepare(self.lanes)
        self.roads = [(LineString(r["pts"]), r) for r in D.in_cell("roads", cell)
                      if r["kind"] in ROADK and len(r["pts"]) > 1]
        self.car = self.sf.get("carriageway")
        self.tb = self.sf.get("tram_bed")
        self._hb, self._lb = {}, {}

    def hb(self, mrg):
        if mrg not in self._hb: self._hb[mrg] = self.hs if mrg <= 0 else self.hs.buffer(mrg)
        return self._hb[mrg]

    def lb(self, mrg):
        if mrg not in self._lb: self._lb[mrg] = self.lanes if mrg <= 0 else self.lanes.buffer(mrg)
        return self._lb[mrg]

    def cls(self, x, y):
        q = Point(x, y)
        for k in CLS_KEYS:
            g = self.sf.get(k)
            if g is not None and g.contains(q): return k
        return None

    def z(self, x, y):
        return float(ground(x, y)) + _DZ.get(self.cls(x, y), .06)

    def free(self, x, y, mrg=0.0, soft=False):
        """open ground: no building, no traffic lane, inside the cell; soft = only on yard/grass/dirt"""
        q = Point(x, y)
        if not (X0 + 1.5 < x < X1 - 1.5 and Y0 + 1.5 < y < Y1 - 1.5): return False
        if self.hb(mrg).covers(q) or self.lb(mrg).covers(q): return False
        if self.car is not None and self.car.contains(q): return False
        if self.tb is not None and self.tb.contains(q): return False
        if soft and self.cls(x, y) not in ("yard", "grass", "bare", "wood", "path_unpaved"): return False
        return True


def _edge_pt(b, ent):
    """(x, y, nx, ny) of an entrance on the facade, n outward"""
    ring = b.ring; n = len(ring)
    e = next((e for e in (b.edges or []) if e["i"] == ent["edge"]), None)
    i = ent["edge"]
    p0, p1 = ring[i], ring[(i + 1) % n]
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1.0
    ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
    at = min(max(ent.get("at", L / 2), 0.4), L - 0.4)
    x, y = p0[0] + ux * at, p0[1] + uy * at
    nx, ny = uy, -ux                                    # CCW ring: outward is to the right
    if e and e.get("normal"):
        vx, vy = e["normal"]
        if vx * nx + vy * ny < 0: nx, ny = -nx, -ny
    return x, y, nx, ny


def _desire_lines(S, m):
    """worn dirt from the doors to the kerb: walk out of every entrance towards the nearest street"""
    paths = []
    for b in D.in_cell("buildings", "c18_15"):
        for ent in (b.entrances or []):
            x, y, nx, ny = _edge_pt(b, ent)
            sx, sy = x + nx * .9, y + ny * .9
            if not S.free(sx, sy, .1): continue
            best, bd = None, 1e18
            for g, _r in S.roads:
                q = nearest_points(Point(sx, sy), g)[1]
                d = (q.x - sx) ** 2 + (q.y - sy) ** 2
                if d < bd: bd, best = d, (q.x, q.y)
            if best is None or bd > 60 ** 2: continue
            dx, dy = best[0] - sx, best[1] - sy
            L = math.hypot(dx, dy) or 1.0
            dx, dy = dx / L, dy / L
            pts = [(sx, sy)]
            px, py = sx, sy
            for _ in range(46):
                px, py = px + dx * .9, py + dy * .9
                q = Point(px, py)
                if S.hs.covers(q) or S.lanes.covers(q) or (S.car is not None and S.car.contains(q)): break
                if not (X0 + 1 < px < X1 - 1 and Y0 + 1 < py < Y1 - 1): break
                pts.append((px, py))
            if len(pts) > 2: paths.append(LineString(pts))
    if not paths: return
    g = shapely.union_all([p.buffer(.55, cap_style=2) for p in paths]).intersection(sbox(X0 + .5, Y0 + .5, X1 - .5, Y1 - .5))
    m.drape("soil", g, PATH_DZ, 2.0, "#cfc4ae")


def _cafe(S, b):
    """(x, y, angle) of the cafe terrace paving in front of the cafe on Laiosh Kosjut 35"""
    pois = [p for p in (b.pois or []) if p["kind"] == "amenity=cafe"]
    if not pois: return None
    x, y, nx, ny = _edge_pt(b, {"edge": pois[0]["edge"], "at": pois[0]["at"]})
    cx, cy = x + nx * 3.2, y + ny * 3.2
    if not S.free(cx, cy, .2): return None
    return cx, cy, math.degrees(math.atan2(ny, nx))


def _clothes_lines(S, m):
    """thin wires between poles in the free garden strips of the old house quarter"""
    houses = [b for b in D.in_cell("buildings", "c18_15")
              if (b.levels or 0) <= 3 and b.kind in ("house", "detached", "semidetached_house", "yes", "residential", "apartments")]
    r = rng("c18_15", "clothesline")
    posts = []
    for b in houses:
        poly = Polygon(b.ring); bx = poly.bounds
        c = poly.representative_point()
        for _ in range(6):
            a = r.uniform(0, 2 * math.pi)
            rx, ry = (bx[2] - bx[0]) / 2 + 1.6, (bx[3] - bx[1]) / 2 + 1.6
            x, y = c.x + math.cos(a) * rx, c.y + math.sin(a) * ry
            if S.free(x, y, .1, soft=True): posts.append((x, y))
    made, used = 0, set()
    for i, (x0, y0) in enumerate(posts):
        if made >= 5 or i in used: continue
        best, bd = None, 1e18
        for j, (x1, y1) in enumerate(posts):
            if j in used: continue
            d = math.hypot(x1 - x0, y1 - y0)
            if 3.5 < d < 9 and d < bd: best, bd = (x1, y1), d
        if not best: continue
        x1, y1 = best
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if not all(S.free(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, .05, soft=True) for t in (.25, .5, .75)): continue
        z0 = S.z(x0, y0)
        for px, py in ((x0, y0), (x1, y1)):
            m.box("wood", (px, py, S.z(px, py) + 1.1), (.09, .09, 2.2), 0, "#7a6248")
        m.tube("pvc", [(x0, y0, z0 + 2.1), (mx, my, z0 + 1.95), (x1, y1, z0 + 2.1)], .012, 4, "#cfcabc")
        used.add(i); used.add(j)
        made += 1


def build(cell, m, lod):
    if lod >= 1: return                                       # nothing at distance
    S = _Site(cell)
    _desire_lines(S, m)
    b = D.by_id.get("w299042252")
    if b:
        t = _cafe(S, b)
        if t:
            cx, cy, ang = t
            poly = shapely.affinity.rotate(sbox(-2.6, -1.9, 2.6, 1.9), ang + 90, origin=(0, 0))
            m.drape("paving_slab", shapely.affinity.translate(poly, cx, cy), .12, 2.0, "#c9c2b2")
    _clothes_lines(S, m)
    m.cover("c18_15")


# ======================================================================  props
def _trees(S, r):
    """courtyard trees on soft ground, spread out; returns [(x, y, name, scale)]"""
    soft = shapely.union_all([g for g in (S.sf.get("yard"), S.sf.get("grass"), S.sf.get("bare"))
                              if g is not None and not g.is_empty])
    shapely.prepare(soft)
    cand = []
    for gx in range(int(X0) + 4, int(X1) - 3, 3):
        for gy in range(int(Y0) + 4, int(Y1) - 3, 3):
            x, y = gx + r.uniform(-1.2, 1.2), gy + r.uniform(-1.2, 1.2)
            if not soft.contains(Point(x, y)): continue
            if not S.free(x, y, 2.4): continue
            cand.append((x, y))
    r.shuffle(cand)
    out = []
    names = [n for n, _, _ in TREE_MIX]; ws = [w for _, w, _ in TREE_MIX]
    hts = {n: h for n, _, h in TREE_MIX}
    for x, y in cand:
        if len(out) >= 22: break
        if any(math.hypot(x - a, y - b) < 7.5 for a, b, _, _ in out): continue
        n = r.choices(names, ws)[0]
        out.append((x, y, n, hts[n] * r.uniform(.75, 1.1) / NOM[n]))
    return out


def place(cell):
    S = _Site(cell)
    r = rng(cell, "place")
    trees = _trees(S, r)
    for x, y, n, k in trees:
        yield "trees/" + n, x, y, S.z(x, y), r.uniform(0, 360), k
    # benches: some under the courtyard trees, some by the bus stops on the boulevard bend
    seats = [(x + r.uniform(-2.2, 2.2), y + r.uniform(-2.2, 2.2)) for x, y, _, _ in trees[::5]]
    for p in D.points.get("bus_stop", []):
        if p.get("cell") != cell: continue
        a = math.radians(p.get("road_dir", 0) + 90)
        seats.append((p["x"] + math.cos(a) * 3.5, p["y"] + math.sin(a) * 3.5))
    for x, y in seats:
        if not S.free(x, y, .3): continue
        yield "furniture/bench_iron" if r.random() < .6 else "furniture/bench", x, y, S.z(x, y), r.uniform(0, 360), r.uniform(.92, 1.05)
    # picnic tables: the cafe terrace first, then two in the courts
    b = D.by_id.get("w299042252")
    if b:
        t = _cafe(S, b)
        if t:
            cx, cy, ang = t
            a = math.radians(ang)
            for s in (-1.5, 0.2, 1.8):
                px, py = cx - math.sin(a) * s * 1.4, cy + math.cos(a) * s * 1.4
                if S.free(px, py, .2):
                    yield "furniture/picnic_table", px, py, S.z(px, py), r.uniform(0, 360), 1.0
    for x, y, _, _ in trees[3::9]:
        px, py = x + r.uniform(-3, 3), y + r.uniform(-3, 3)
        if S.free(px, py, .3, soft=True):
            yield "furniture/picnic_table", px, py, S.z(px, py), r.uniform(0, 360), 1.0
    # bike racks by two shop blocks on the boulevard
    for bid in ("w298904449", "w298799421"):
        b2 = D.by_id.get(bid)
        if not b2 or not b2.entrances: continue
        x, y, nx, ny = _edge_pt(b2, b2.entrances[0])
        px, py = x + nx * 2.6, y + ny * 2.6
        if S.free(px, py, .2):
            yield "furniture/bike_rack", px, py, S.z(px, py), math.degrees(math.atan2(ny, nx)) + 90, 1.0
    # a hydrant by two crossings, on the pavement side
    for p in [p for p in D.points.get("crossing", []) if p.get("cell") == cell][:2]:
        a = math.radians(p.get("road_dir", 0) + 90)
        px, py = p["x"] + math.cos(a) * 3.0, p["y"] + math.sin(a) * 3.0
        if S.cls(px, py) in ("pavement", "path_paved") and not S.lanes.contains(Point(px, py)):
            yield "furniture/hydrant", px, py, S.z(px, py), 0.0, 1.0