"""c28_23 (service and warehouse belt between the boulevard and the rail): worn gravel-soil
tracks from the warehouse doors to the service road, steel containers and bins by the sheds,
bollards at the guard hut, a worn walk into the wood patch, and the light yard life of the
 few flats on Павлина Унуфриева and the Culture Lab entrance. Everything stands on the real
surfaces and never in a traffic lane."""
import math
import shapely
from shapely.geometry import Point, LineString, box as SBox
from ks import D, ground, rng, surfaces, cell_box, kit
from ks import roads as R

_BLOCK = ("building", "cut", "carriageway", "tram_bed", "water", "cycleway")
_DZ = {"pavement": .13, "path_paved": .13, "cycleway": .13, "steps": .13,
       "path_unpaved": .02, "grass": .06, "wood": .06, "yard": .06, "bare": .06,
       "flowerbed": .06, "industrial": .06, "parking": .0}
_WALK = ("yard", "grass", "bare", "parking", "path_unpaved", "wood", "pavement", "path_paved", "industrial")
_FURN = ("furniture/container", "furniture/container_green")
_TRACKS = 20


def _polys(g):
    if g is None or g.is_empty: return []
    return list(g.geoms) if g.geom_type.startswith("Multi") else [g]


_C = {}
def _ctx(cell):
    c = _C.get(cell)
    if c is None:
        sf = surfaces(cell)
        preps = [(k, v) for k, v in sf.items() if v is not None and not v.is_empty]
        for _, g in preps: shapely.prepare(g)
        inner = cell_box(cell).buffer(-2.5)
        hs = [b.poly() for b in D.buildings if SBox(*D.cells[cell]["bounds"]).buffer(30).intersects(b.poly())]
        for g in hs: shapely.prepare(g)
        c = _C[cell] = (preps, inner, hs, sf)
    return c


def _surf(preps, x, y):
    p = Point(x, y)
    for k, g in preps:
        if g.contains(p): return k
    return None


def _free(sf, inner):
    """Ground a track or a container may stand on: yards, industrial ground, bare -- minus roads and buildings."""
    def U(keys):
        gs = [sf[k] for k in keys if sf.get(k) is not None and not sf[k].is_empty]
        return shapely.union_all(gs) if gs else shapely.Polygon()
    blocked = U(_BLOCK + ("pavement", "path_paved"))
    g = U(("yard", "grass", "bare", "wood", "industrial", "parking")).difference(blocked).intersection(inner)
    shapely.prepare(g)
    return g


def _track(m, preps, inner, x0, y0, nx, ny, maxl, width, dz, mat, tint=None, stop=(("carriageway",),)):
    """A worn strip from (x0, y0) along the unit normal, stopped where the ground stops being
    walkable or hits a stop surface."""
    pts, d = [(x0, y0)], 0.
    while d < maxl:
        x, y = x0 + nx * (d + .7), y0 + ny * (d + .7)
        s = _surf(preps, x, y)
        if not inner.contains(Point(x, y)) or s not in _WALK: break
        if any(s in group for group in stop): break
        pts.append((x, y)); d += .7
    if len(pts) < 3: return None
    line = LineString(pts)
    m.drape("gravel", line.buffer(width / 2 + .35, cap_style=1), dz - .03, 3.)
    m.drape(mat, line.buffer(width / 2, cap_style=1), dz, 2., tint)
    return pts


def _container(m, x, y, rot, color):
    """a rusted steel container on the yard"""
    z = ground(x, y)
    m.box("metal", (x, y, z + 1.3), (6.0, 2.4, 2.6), rot=rot, color=color)
    for u in (-2.6, -1.3, 0., 1.3, 2.6):
        cx, cy = x + math.cos(math.radians(rot)) * u, y + math.sin(math.radians(rot)) * u
        m.box("metal_dark", (cx, cy, z + 1.3), (.08, 2.5, 2.65), rot=rot, color="#4a4438")


def build(cell, m, lod):
    if lod > 0: return
    preps, inner, hs, sf = _ctx(cell)
    free = _free(sf, inner)

    # ---- worn gravel tracks from the warehouse / shed doors towards the service road
    made = 0
    for b in D.in_cell("buildings", cell):
        if b.get("kind") not in ("warehouse", "transportation", "industrial", "commercial", "shed", "yes"): continue
        if b.get("levels", 1) > 2 and b["id"] not in ("w871384296", "w166922754"): continue
        r = rng(b.id, "yard")
        cands = [e for e in b.edges if e.get("road") and e["len"] > 5 and e.get("party", 0) < .5]
        if not cands: continue
        for e in (r.sample(list(cands), min(len(cands), 2)) if made < _TRACKS else []):
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            t = r.uniform(.25, .75)
            sx, sy = p[0] + (q[0] - p[0]) * t + nx * .2, p[1] + (q[1] - p[1]) * t + ny * .2
            if _track(m, preps, inner, sx, sy, nx, ny, 40., 3.2, .08, "gravel"): made += 1

    # ---- a worn walk from the service road into the big wood patch
    wood = [g for g in _polys(sf.get("wood")) if g.area > 800]
    for w in wood[:2]:
        r = rng("wood" + str(round(w.centroid.x)), "walk")
        c = w.centroid
        # start on the wood edge nearest the middle of the cell service road
        road = next((rd for rd in D.in_cell("roads", cell) if rd["id"] == "w329302008"), None)
        if not road: continue
        ln = LineString([pt[:2] for pt in road["pts"]])
        tp = ln.interpolate(ln.project(c))
        dx, dy = c.x - tp.x, c.y - tp.y
        L = math.hypot(dx, dy) or 1
        sx, sy = tp.x + dx / L * 2., tp.y + dy / L * 2.
        pts = []
        for i in range(40):                                         # only through the wood itself
            x, y = sx + dx / L * i * .8, sy + dy / L * i * .8
            if not w.contains(Point(x, y)) or not inner.contains(Point(x, y)): break
            pts.append((x, y))
        if len(pts) > 6:
            line = LineString(pts)
            m.drape("gravel", line.buffer(.95, cap_style=1), .05, 3.)
            m.drape("soil", line.buffer(.6, cap_style=1), .08, 2.)

    # ---- the green pocket by Павлина Унуфриева: a worn crossing of the little grass
    g0 = [g for g in _polys(sf.get("grass")) if g.area > 150 and 3900 < g.centroid.x < 3945 and 3120 < g.centroid.y < 3160]
    for g in g0[:1]:
        c = g.centroid
        r = rng("pocket", "cross")
        a = r.uniform(0, 180)
        hx, hy = math.cos(math.radians(a)) * 28, math.sin(math.radians(a)) * 28
        pts = []
        for i in range(57):
            x, y = c.x - hx + 2 * hx * i / 56, c.y - hy + 2 * hy * i / 56
            if g.buffer(.5).contains(Point(x, y)): pts.append((x, y))
        if len(pts) > 4:
            line = LineString(pts)
            m.drape("gravel", line.buffer(.85, cap_style=1), .04, 3.)
            m.drape("soil", line.buffer(.55, cap_style=1), .07, 2.)

    # ---- paved forecourt in front of the Culture Lab entrance
    b = D.by_id.get("w166920580")
    if b:
        r = rng("w166920580", "fore")
        cands = [e for e in b.edges if e.get("road") and e["len"] > 4 and e.get("party", 0) < .5]
        if cands:
            e = max(cands, key=lambda e: e["len"])
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            for u0, u1 in ((.25, .75),):
                ax, ay = p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0
                bx, by = p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1
                from shapely.geometry import Polygon
                ring = [(ax + nx * .1, ay + ny * .1), (bx + nx * .1, by + ny * .1),
                        (bx + nx * 3.2, by + ny * 3.2), (ax + nx * 3.2, ay + ny * 3.2)]
                poly = Polygon(ring)
                if poly.is_valid and not poly.is_empty and inner.contains(poly.representative_point()):
                    m.drape("paving_slab", poly, .13, 3.)


def place(cell):
    preps, inner, hs, sf = _ctx(cell)

    def surf(x, y):
        return _surf(preps, x, y)

    def z(x, y):
        return float(ground(x, y)) + _DZ.get(surf(x, y), .06)

    def ok(x, y, want, half=0.):
        c = surf(x, y)
        if c is None or c not in want or not inner.contains(Point(x, y)): return False
        if R.in_lane(x, y, .45): return False
        p = Point(x, y)
        if any(g.distance(p) < 1.5 + half for g in hs): return False
        return True

    out = []
    # containers and bins by the big warehouse and the transport sheds
    for bid, spots in (("w166920401", ((-1, 1),)), ("w460244366", ((1, 0),)), ("w460244356", ((1, 0),))):
        b = D.by_id.get(bid)
        if not b: continue
        r = rng(bid, "cont")
        cands = [e for e in b.edges if e.get("road") and e["len"] > 8 and e.get("party", 0) < .5]
        if not cands: continue
        e = max(cands, key=lambda e: e["len"])
        p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
        nx, ny = e["normal"]
        for t in (.18, .5):
            x, y = p[0] + (q[0] - p[0]) * t + nx * 5.5, p[1] + (q[1] - p[1]) * t + ny * 5.5
            if ok(x, y, ("industrial", "yard", "bare", "parking", "grass"), half=3.4):
                out.append(("furniture/container", x, y, z(x, y), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), 1.0))
                break
    # bins by the guard hut and the market sheds
    for x, y in ((3901.5, 3040.5), (3906.5, 3040.)):
        if ok(x, y, ("industrial", "yard", "bare", "parking"), half=.7):
            out.append(("furniture/bin_steel", x, y, z(x, y), 20, 1.0))
    # bollards in front of the guard hut gate
    for x, y in ((3902.5, 3038.), (3905.5, 3038.)):
        if ok(x, y, ("industrial", "yard", "bare"), half=.4):
            out.append(("furniture/bollard", x, y, z(x, y), 0, 1.0))
    # bench by the wood patch walk and one at the green pocket
    if ok(3911., 3131., ("grass", "wood", "yard", "path_unpaved"), half=1.1):
        out.append(("furniture/bench", 3911., 3131., z(3911., 3131.), 205, 1.0))
    if ok(3925., 3140., ("grass", "yard"), half=1.1):
        out.append(("furniture/bench", 3925., 3140., z(3925., 3140.), 25, 1.0))
    # bench and bin at the Culture Lab forecourt
    b = D.by_id.get("w166920580")
    if b:
        cands = [e for e in b.edges if e.get("road") and e["len"] > 4 and e.get("party", 0) < .5]
        if cands:
            e = max(cands, key=lambda e: e["len"])
            p, q = b.ring[e["i"]], b.ring[(e["i"] + 1) % len(b.ring)]
            nx, ny = e["normal"]
            x, y = (p[0] + q[0]) / 2 + nx * 2.4, (p[1] + q[1]) / 2 + ny * 2.4
            if ok(x, y, ("yard", "grass", "bare", "industrial", "pavement", "path_paved"), half=1.1):
                out.append(("furniture/bench", x, y, z(x, y), math.degrees(math.atan2(-ny, -nx)), 1.0))
            x, y = (p[0] + q[0]) / 2 + (q[0] - p[0]) / (e["len"] or 1) * 4. + nx * 1.4, (p[1] + q[1]) / 2 + (q[1] - p[1]) / (e["len"] or 1) * 4. + ny * 1.4
            if ok(x, y, ("yard", "grass", "bare", "industrial", "pavement", "path_paved"), half=.7):
                out.append(("furniture/bin_steel", x, y, z(x, y), math.degrees(math.atan2(ny, nx)), 1.0))
    return out